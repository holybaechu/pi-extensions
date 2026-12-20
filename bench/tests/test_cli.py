import argparse
import hashlib
import json
import os
import re
import shutil

import pytest

from pi_bench import cli
from pi_bench import extension
from pi_bench import harbor_io
from pi_bench import pack
from pi_bench import suite
from pi_bench.cli import pick, prompt_size_line
from pi_bench.suite import Task

SHELLMODE = extension.load("pi-shellmode")
CONFIG = SHELLMODE.suite
MODEL = ["--model", "claude-sonnet-5-5"]


@pytest.fixture(autouse=True)
def pkg(shellmode):
    """Every command here runs pi-shellmode's suite, with its runs, jobs and results in a temp dir."""
    return shellmode


def run_cli(argv: list[str]) -> int:
    return cli.main(["pi-shellmode", *argv])


UNFETCHED = {
    "source": "shellbench",
    "task": "no-such-task",
    "split": "heldout",
    "task_digest": "sha256:0",
    "image": None,
    "image_digest": None,
}


def test_the_prompt_size_line_shows_both_arms_and_the_signed_difference():
    line = prompt_size_line("shellbench:t1", {"baseline": ("main", 41_210), "candidate": ("worktree", 39_877)})
    assert line == (
        "shellbench:t1: baseline main 41,210 chars, candidate worktree 39,877 chars, candidate - baseline -1,333 chars"
    )


def test_an_arm_that_sent_no_request_shows_a_dash_instead_of_failing_the_report():
    line = prompt_size_line("swe-rebench:t2", {"baseline": ("main", None), "candidate": ("worktree", 39_877)})
    assert line == (
        "swe-rebench:t2: baseline main - chars, candidate worktree 39,877 chars, candidate - baseline - chars"
    )


def test_the_prompt_size_line_shows_every_arm_and_the_candidate_less_each_baseline():
    line = prompt_size_line(
        "shellbench:t1",
        {"codemode": ("pi:codemode", 12_000), "default": ("pi:default", None), "candidate": ("worktree", 39_877)},
    )
    assert line == (
        "shellbench:t1: codemode pi:codemode 12,000 chars, default pi:default - chars, "
        "candidate worktree 39,877 chars, candidate - codemode +27,877 chars, candidate - default - chars"
    )


def test_ab_picks_one_split_and_only_the_named_sources():
    tasks = [
        {"task": "a", "split": "heldout", "source": "automationbench"},
        {"task": "b", "split": "heldout", "source": "shellbench"},
        {"task": "c", "split": "dev", "source": "automationbench"},
    ]
    assert [t["task"] for t in pick(tasks, "heldout", ["automationbench"])] == ["a"]
    assert [t["task"] for t in pick(tasks, "heldout", None)] == ["a", "b"]


def ab_argv(tmp_path, monkeypatch, tasks):
    (tmp_path / "frozen.json").write_text(json.dumps({"tasks": tasks}), encoding="utf-8")
    (tmp_path / "prereg.md").write_text("", encoding="utf-8")
    return [
        "ab",
        "--baseline",
        "main",
        "--split",
        "heldout",
        "--prereg",
        str(tmp_path / "prereg.md"),
        "--frozen",
        str(tmp_path / "frozen.json"),
        *MODEL,
    ]


@pytest.mark.parametrize(
    "baselines, refusal",
    [
        (["pi:nope"], "pi:nope: no such preset; known: pi:default, pi:codemode, pi:direct"),
        (["main", "pi:codemode"], "main: with several baselines, name each one as name=spec"),
        (["a=main", "a=pi:codemode"], "a: two baselines have this name"),
        (["candidate=main"], "candidate: an arm name matches [a-z][a-z0-9-]* and is not candidate"),
        (["no-such-ref-x7"], "no-such-ref-x7: not a commit"),
    ],
)
def test_ab_refuses_baselines_it_cannot_name_or_run_before_anything_else(
    tmp_path, monkeypatch, capsys, baselines, refusal
):
    argv = ab_argv(tmp_path, monkeypatch, [UNFETCHED])
    assert run_cli([*argv, "--baseline", *baselines]) == 1
    assert capsys.readouterr().out == f"refusing: {refusal}\n"


def test_a_stock_arm_plans_its_preset_settings_and_exposure_and_packs_nothing(tmp_path):
    planned = cli.plan_arms(
        tmp_path, {"codemode": "pi:codemode", "default": "pi:default", "direct": "pi:direct"}, "pi-shellmode"
    )
    assert planned == {
        "codemode": {
            "pi": "codemode",
            "exposure": None,
            "settings": {"defaultTools": ["+codemode"], "codemode": {"mode": "only"}},
        },
        "default": {"pi": "default", "settings": {}, "exposure": None},
        "direct": {"pi": "direct", "settings": {}, "exposure": "direct"},
    }
    assert list(tmp_path.iterdir()) == []


def test_with_one_baseline_the_arms_take_turns_going_first_as_before():
    orders = [cli.arm_order(["candidate", "baseline"], index, rep) for rep in (1, 2) for index in range(3)]
    assert orders == [
        ["baseline", "candidate"],
        ["candidate", "baseline"],
        ["baseline", "candidate"],
        ["candidate", "baseline"],
        ["baseline", "candidate"],
        ["candidate", "baseline"],
    ]


def test_with_two_baselines_each_arm_goes_first_once_in_three_tasks_and_once_in_three_reps():
    arms = ["candidate", "codemode", "default"]
    assert [cli.arm_order(arms, index, 1) for index in range(3)] == [
        ["codemode", "default", "candidate"],
        ["default", "candidate", "codemode"],
        ["candidate", "codemode", "default"],
    ]
    assert [cli.arm_order(arms, 0, rep)[0] for rep in (1, 2, 3)] == ["codemode", "default", "candidate"]


def test_ab_refuses_a_pick_with_no_frozen_tasks(tmp_path, monkeypatch, capsys):
    argv = ab_argv(tmp_path, monkeypatch, [UNFETCHED])
    assert run_cli([*argv, "--sources", "automationbench"]) == 1
    assert capsys.readouterr().out == f"no heldout tasks from automationbench in {tmp_path / 'frozen.json'}\n"


def test_ab_refuses_frozen_tasks_that_are_not_fetched(tmp_path, monkeypatch, capsys):
    assert run_cli(ab_argv(tmp_path, monkeypatch, [UNFETCHED])) == 1
    assert capsys.readouterr().out == "not fetched: no-such-task. Run `fetch` first.\n"


def test_calibrate_plans_a_task_or_source_named_twice_once(capsys):
    swe = suite.candidates("swe-rebench", CONFIG)
    assert run_cli(["calibrate", "--baseline", "pi:default", *MODEL, "--tasks", swe[0].key, swe[0].key]) == 0
    assert capsys.readouterr().out.startswith("1 runs: 1 swe-rebench\n")
    assert run_cli(["calibrate", "--baseline", "pi:default", *MODEL, "--sources", "swe-rebench", "swe-rebench"]) == 0
    assert capsys.readouterr().out.startswith(f"swe-rebench: {len(swe)} candidates\n{len(swe)} runs: ")


def test_a_missing_token_file_ends_the_launch_with_a_message(tmp_path, pkg):
    key = suite.candidates("swe-rebench", CONFIG)[0].key
    with pytest.raises(SystemExit, match="cannot read the token file"):
        run_cli(
            [
                "calibrate",
                "--baseline",
                "pi:default",
                *MODEL,
                "--tasks",
                key,
                "--yes",
                "--token-file",
                str(tmp_path / "missing"),
            ]
        )
    assert not pkg.runs.exists()


def test_oracle_names_only_names_that_match_no_candidate(capsys):
    assert run_cli(["oracle", "shellbench", "--only", "no-such-task"]) == 1
    assert capsys.readouterr().out == "not shellbench candidates: no-such-task\n"


def test_a_task_key_finds_a_confirm_task_as_it_finds_a_candidate():
    for source in ("swe-rebench", "automationbench"):
        task = suite.confirm(source, CONFIG)[0]
        assert cli.find_task(task.key, CONFIG) == task


def test_oracle_over_a_source_with_no_confirm_tasks_says_so_and_runs_nothing(capsys):
    assert run_cli(["oracle", "terminal-bench", "--pool", "confirm"]) == 1
    assert capsys.readouterr().out == "terminal-bench: no confirm tasks yet\n"


def test_oracle_prints_a_dash_for_a_missing_result_and_an_unknown_image(tmp_path, capsys):
    assert cli.print_oracle(tmp_path, [Task("swe-rebench", "no-such-task")], CONFIG, verified=True) == 1
    assert capsys.readouterr().out == f"  {'no-such-task':45} {'MISSING':24} wall -  image - MB compressed  -\n"


def test_oracle_names_the_steps_a_multi_step_task_failed(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.harbor_io, "task_image", lambda task, config: None)
    (tmp_path / "side-projects__abc").mkdir()
    steps = [
        {"step_name": name, "verifier_result": {"rewards": {"reward": reward}}}
        for name, reward in (("ledger-crash", 1.0), ("base-url", 0.0), ("crash-log", 1.0), ("dry-run", 0.0))
    ]
    (tmp_path / "side-projects__abc" / "result.json").write_text(
        json.dumps(
            {"task_name": "side-projects", "verifier_result": {"rewards": {"reward": 0.5}}, "step_results": steps}
        )
    )
    assert cli.print_oracle(tmp_path, [Task("shellbench", "side-projects")], CONFIG, verified=True) == 1
    assert "FAIL reward=0.5 (base-url, dry-run)" in capsys.readouterr().out


def test_a_named_experiment_that_does_not_exist_exits_with_a_message(pkg):
    (pkg.runs / "night").mkdir(parents=True)
    for name in ("night", "nope"):
        with pytest.raises(SystemExit, match=f"^{name}: no such experiment under {re.escape(cli.shown(pkg.runs))}$"):
            run_cli(["stop", name])
    assert list(pkg.runs.rglob("*")) == [pkg.runs / "night"]


def test_the_default_experiment_is_the_newest_launched_not_the_last_touched(pkg, capsys):
    for name, launched in (("c1", 1000), ("c2", 2000)):
        (pkg.runs / name).mkdir(parents=True)
        (pkg.runs / name / "plan.json").write_text("{}", encoding="utf-8")
        os.utime(pkg.runs / name / "plan.json", (launched, launched))
        os.utime(pkg.runs / name, (launched, launched))
    os.utime(pkg.runs / "c1", (3000, 3000))  # a first report written in c1
    assert run_cli(["stop"]) == 0
    assert capsys.readouterr().out.startswith("c2: asked the supervisor to stop")


def test_the_worktree_diff_stat_covers_every_shipped_file_untracked_ones_too(monorepo, tmp_path):
    base = "extensions/pi-shellmode"
    monorepo.package(
        "pi-shellmode",
        ["src", "README.md"],
        {"src/index.ts": b"export {};\n", "README.md": b"# a\n", "docs/notes.md": b"a\n"},
    )
    monorepo.commit()
    monorepo.write(
        {
            f"{base}/README.md": b"# readme changed\n",
            f"{base}/docs/notes.md": b"notes changed\n",
            f"{base}/src/new.ts": b"export {};\n",
        }
    )

    stat = cli.plan_arms(tmp_path / "exp", {"candidate": pack.WORKTREE}, "pi-shellmode")["candidate"]["diff_stat"]
    assert "README.md" in stat and "src/new.ts" in stat and "docs" not in stat


@pytest.fixture
def plain_heldout(tmp_path, monkeypatch):
    """One frozen held-out AutomationBench task, built with upstream's schemas and plain ones."""
    from harbor.publisher.packager import Packager

    monkeypatch.setitem(suite.LOCAL_TASKS, "automationbench", tmp_path / "tasks")
    monkeypatch.setitem(suite.PLAIN_TASKS, "automationbench", tmp_path / "tasks-plain")
    tools = {
        "tools": [
            {"name": "find", "parameters": {"properties": {"q": {}, "n": {"default": 5}}, "required": ["q", "n"]}}
        ]
    }
    for root, required in (("tasks", ["q", "n"]), ("tasks-plain", ["q"])):
        tools["tools"][0]["parameters"]["required"] = required
        (tmp_path / root / "t" / suite.TOOLS_FILE).parent.mkdir(parents=True)
        (tmp_path / root / "t" / suite.TOOLS_FILE).write_text(json.dumps(tools), encoding="utf-8")
        (tmp_path / root / "t" / "task.toml").write_text("", encoding="utf-8")
    digest = "sha256:" + Packager.compute_content_hash(tmp_path / "tasks" / "t")[0]
    (tmp_path / "token").write_text("sk-ant-oat01-test", encoding="utf-8")
    task = {
        "source": "automationbench",
        "task": "t",
        "split": "heldout",
        "task_digest": digest,
        "image": None,
        "image_digest": None,
    }
    return [
        *ab_argv(tmp_path, monkeypatch, [task]),
        "--baseline",
        "pi:default",
        "--candidate",
        "pi:direct",
        "--token-file",
        str(tmp_path / "token"),
        "--tool-schemas",
        "plain",
    ]


def test_ab_on_the_plain_build_plans_the_frozen_tasks_and_records_the_tool_schemas(
    tmp_path, monkeypatch, capsys, plain_heldout
):
    started = []
    monkeypatch.setattr(cli, "start", lambda exp, plan: started.append(plan) or 0)
    assert run_cli([*plain_heldout, "--yes"]) == 0
    assert "AutomationBench tool schemas: plain\n" in capsys.readouterr().out
    [plan] = started
    assert plan["tool_schemas"] == "plain"
    assert {run["name"] for run in plan["runs"]} == {"t"}


def test_ab_on_the_plain_build_refuses_one_that_is_not_the_frozen_task_with_fewer_parameters_required(
    tmp_path, monkeypatch, capsys, plain_heldout
):
    (tmp_path / "tasks-plain" / "t" / "task.toml").write_text("[agent]", encoding="utf-8")
    assert run_cli(plain_heldout) == 1
    assert capsys.readouterr().out == (
        f"refusing: tasks changed since {tmp_path / 'frozen.json'} pinned them\n"
        "  t: task.toml differs beyond the required parameters\n"
    )


def test_ab_on_upstreams_build_records_it_and_needs_no_plain_build(tmp_path, monkeypatch, plain_heldout):
    started = []
    monkeypatch.setattr(cli, "start", lambda exp, plan: started.append(plan) or 0)
    shutil.rmtree(tmp_path / "tasks-plain")
    assert run_cli([*plain_heldout, "--tool-schemas", "upstream", "--yes"]) == 0
    assert started[0]["tool_schemas"] == "upstream"


def test_ab_on_the_plain_build_needs_the_upstream_build_it_is_checked_against(tmp_path, capsys, plain_heldout):
    shutil.rmtree(tmp_path / "tasks")
    assert run_cli(plain_heldout) == 1
    assert capsys.readouterr().out == "not fetched: t. Run `fetch` first.\n"


def test_ab_refuses_plain_tool_schemas_when_no_picked_task_has_a_plain_build(tmp_path, monkeypatch, capsys):
    assert run_cli([*ab_argv(tmp_path, monkeypatch, [UNFETCHED]), "--tool-schemas", "plain"]) == 1
    assert capsys.readouterr().out == "refusing: --tool-schemas plain, and no picked task has a plain build\n"


def test_dry_runs_the_build_that_tool_schemas_names(tmp_path, monkeypatch):
    from pi_bench import dry

    monkeypatch.setitem(suite.LOCAL_TASKS, "automationbench", tmp_path / "tasks")
    monkeypatch.setitem(suite.PLAIN_TASKS, "automationbench", tmp_path / "tasks-plain")
    for root in ("tasks", "tasks-plain"):
        (tmp_path / root / "finance-4060").mkdir(parents=True)
        (tmp_path / root / "finance-4060" / "task.toml").write_text("", encoding="utf-8")
    ran = []
    monkeypatch.setattr(cli, "plan_arms", lambda root, specs, name: {})
    monkeypatch.setattr(dry, "run", lambda tasks, *args, **kwargs: ran.extend(tasks) or [])
    argv = ["dry", "--baseline", "pi:default", "--tasks", "automationbench:finance-4060", "--judge-task", ""]
    assert run_cli([*argv, "--tool-schemas", "plain"]) == 0
    assert run_cli(argv) == 0
    assert [task.local_dir.parent.name for task in ran] == ["tasks-plain", "tasks"]


def test_ab_on_the_plain_build_refuses_frozen_tasks_built_only_with_upstreams_schemas(tmp_path, capsys, plain_heldout):
    shutil.rmtree(tmp_path / "tasks-plain")
    assert run_cli(plain_heldout) == 1
    assert capsys.readouterr().out == "not fetched: t. Run `fetch` first.\n"


REGISTRY_DIGEST = "sha256:" + "1" * 64
LOCAL_DIGEST = "sha256:" + "2" * 64
IMAGE_DIGEST = "sha256:" + "3" * 64
IMAGE = f"debian:trixie-slim@{IMAGE_DIGEST}"


@pytest.fixture
def two_confirm_tasks(tmp_path, monkeypatch):
    """A registry task and a fetched local task are the only confirm tasks; the registry and Docker answer."""
    (tmp_path / "local" / "a-1").mkdir(parents=True)
    (tmp_path / "local" / "a-1" / "task.toml").write_text("", encoding="utf-8")
    monkeypatch.setitem(suite.LOCAL_TASKS, "automationbench", tmp_path / "local")
    confirm = {"swe-rebench": [Task("swe-rebench", "r-1")], "automationbench": [Task("automationbench", "a-1")]}
    monkeypatch.setattr(suite, "confirm", lambda source, config: confirm.get(source, []))
    monkeypatch.setattr(harbor_io, "registry_task_digest", lambda task, config: REGISTRY_DIGEST)
    monkeypatch.setattr(
        harbor_io, "task_digest", lambda task, config, digest=None: LOCAL_DIGEST if task.local_dir else digest
    )
    monkeypatch.setattr(harbor_io, "task_image", lambda task, config, digest=None: IMAGE)
    monkeypatch.setattr(harbor_io, "image_digest", lambda image: image.split("@")[1])
    return tmp_path / "confirm.json"


def test_pin_writes_each_confirm_task_with_the_fields_a_frozen_json_entry_has(two_confirm_tasks):
    assert run_cli(["pin", "--out", str(two_confirm_tasks)]) == 0
    pinned = json.loads(two_confirm_tasks.read_text(encoding="utf-8"))
    frozen_entry = json.loads(SHELLMODE.frozen.read_text(encoding="utf-8"))["tasks"][0]
    assert set(pinned) == {"created", "rule", "seed", "tasks"}
    assert all(set(entry) == set(frozen_entry) for entry in pinned["tasks"])
    pins = {"prior": None, "split": "confirm", "solve_rate": None, "image": IMAGE, "image_digest": IMAGE_DIGEST}
    assert pinned["tasks"] == [
        {"task": "r-1", "source": "swe-rebench", "task_digest": REGISTRY_DIGEST, **pins},
        {"task": "a-1", "source": "automationbench", "task_digest": LOCAL_DIGEST, **pins},
    ]
    assert pinned["rule"].startswith("swe-rebench: ") and "; automationbench: " in pinned["rule"]
    assert "shellbench" not in pinned["rule"]


def test_pin_refuses_a_task_it_cannot_pin_and_writes_nothing(two_confirm_tasks, monkeypatch, capsys):
    monkeypatch.setattr(
        harbor_io, "task_image", lambda task, config, digest=None: None if task.source == "swe-rebench" else IMAGE
    )
    assert run_cli(["pin", "--out", str(two_confirm_tasks)]) == 1
    assert "\n  r-1: task digest " in capsys.readouterr().out
    assert not two_confirm_tasks.exists()


def ab_on_pinned(path, *extra):
    prereg, token = path.parent / "prereg.md", path.parent / "token"
    prereg.write_text("", encoding="utf-8")
    token.write_text("sk-ant-oat-not-a-real-token", encoding="utf-8")
    return [
        "ab",
        "--frozen",
        str(path),
        "--split",
        "confirm",
        "--candidate",
        "pi:default",
        "--baseline",
        "codemode=pi:codemode",
        "--reps",
        "2",
        "--prereg",
        str(prereg),
        "--token-file",
        str(token),
        *MODEL,
        *extra,
    ]


def test_ab_plans_every_run_of_a_pinned_file_and_records_the_file(two_confirm_tasks, monkeypatch, capsys):
    assert run_cli(["pin", "--out", str(two_confirm_tasks)]) == 0
    capsys.readouterr()
    assert run_cli(ab_on_pinned(two_confirm_tasks)) == 0
    out = capsys.readouterr().out
    assert "\n8 runs: 4 swe-rebench, 4 automationbench\n" in out and out.endswith(
        "Nothing started. Add --yes to launch.\n"
    )
    plans = []
    monkeypatch.setattr(cli, "start", lambda exp, plan: plans.append(plan) or 0)
    assert run_cli(ab_on_pinned(two_confirm_tasks, "--yes", "--name", "confirm")) == 0
    [plan] = plans
    assert plan["frozen"] == two_confirm_tasks.resolve().as_posix()
    assert plan["frozen_sha256"] == hashlib.sha256(two_confirm_tasks.read_bytes()).hexdigest()
    assert len(plan["runs"]) == 8 and {run["split"] for run in plan["runs"]} == {"confirm"}


def test_ab_refuses_a_pinned_file_whose_task_changed_since(two_confirm_tasks, monkeypatch, capsys):
    assert run_cli(["pin", "--out", str(two_confirm_tasks)]) == 0
    monkeypatch.setattr(
        harbor_io, "task_digest", lambda task, config, digest=None: "sha256:new" if task.local_dir else digest
    )
    capsys.readouterr()
    assert run_cli(ab_on_pinned(two_confirm_tasks)) == 1
    assert capsys.readouterr().out == (
        f"refusing: tasks changed since {two_confirm_tasks} pinned them\n"
        f"  a-1: task sha256:new != frozen {LOCAL_DIGEST}\n"
    )


@pytest.fixture
def pinned_terminal_bench(pkg, monkeypatch):
    """terminal-bench as a source that takes no calibration, and swe-rebench frozen by peak prompt; the registry and
    Docker answer."""
    terminal = pkg.suite["sources"]["terminal-bench"]
    del terminal["splits"]
    terminal["split"] = "long"
    pkg.suite["sources"]["swe-rebench"]["min_peak_prompt_tokens"] = 100_000
    monkeypatch.setattr(harbor_io, "registry_task_digest", lambda task, config: REGISTRY_DIGEST)
    monkeypatch.setattr(harbor_io, "task_image", lambda task, config, digest=None: IMAGE)
    monkeypatch.setattr(harbor_io, "image_digest", lambda image: image.split("@")[1])
    return pkg.suite


def test_pin_writes_every_candidate_of_a_pinned_source_and_keeps_every_other_source(pinned_terminal_bench, pkg):
    kept = {"task": "t1", "source": "shellbench", "split": "heldout"}
    pkg.bench.mkdir(parents=True)
    pkg.frozen.write_text(json.dumps({"sources": {"shellbench": {"rule": "r"}}, "tasks": [kept]}))
    assert run_cli(["pin", "terminal-bench"]) == 0
    assert run_cli(["pin", "terminal-bench"]) == 0
    frozen = json.loads(pkg.frozen.read_text(encoding="utf-8"))
    assert frozen["sources"]["shellbench"] == {"rule": "r"}
    assert (
        frozen["sources"]["terminal-bench"]["rule"]
        == "every candidate in suite.toml, in the long split; no calibration"
    )
    assert frozen["tasks"] == [kept] + [
        {
            "task": task.name,
            "source": "terminal-bench",
            "split": "long",
            "task_digest": REGISTRY_DIGEST,
            "image": IMAGE,
            "image_digest": IMAGE_DIGEST,
        }
        for task in suite.candidates("terminal-bench", CONFIG)
    ]


def test_calibrate_by_default_plans_every_source_but_a_pinned_one(pinned_terminal_bench, capsys):
    run_cli(["calibrate", "--baseline", "pi:default", *MODEL])
    planned = [line.partition(":")[0] for line in capsys.readouterr().out.splitlines() if " candidates" in line]
    assert planned == [source for source in suite.sources(CONFIG) if source != "terminal-bench"]


@pytest.mark.parametrize("argv", [["pin", "shellbench"], ["freeze", "--sources", "terminal-bench"]])
def test_freeze_takes_only_calibrated_sources_and_pin_only_a_pinned_one(pinned_terminal_bench, argv, capsys):
    with pytest.raises(SystemExit) as exit:
        run_cli(argv)
    assert exit.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def calibration(runs_dir, name, baseline, source):
    (runs_dir / name).mkdir(parents=True)
    plan = {
        "name": name,
        "kind": "calibrate",
        "model": "claude-sonnet-5-5",
        "arms": {"baseline": baseline},
        "runs": [
            {
                "key": {"task": f"{source}:t", "arm": "baseline", "rep": 1, "model": "m"},
                "source": source,
                "name": "t",
                "split": None,
            }
        ],
    }
    (runs_dir / name / "plan.json").write_text(json.dumps(plan), encoding="utf-8")


def test_a_freeze_by_peak_prompt_takes_only_stock_pi_calibrations(pinned_terminal_bench, pkg, capsys):
    calibration(pkg.runs, "c-stock", {"pi": "default", "settings": {}, "exposure": None}, "swe-rebench")
    calibration(pkg.runs, "c-ref", {"extension": "pi-shellmode", "ref": "main", "commit": "0" * 40}, "swe-rebench")
    assert run_cli(["freeze", "c-stock", "c-ref"]) == 1
    assert capsys.readouterr().out == (
        "refusing: swe-rebench freeze from pi:default calibrations only, and these ran another baseline: c-ref\n"
    )


@pytest.mark.parametrize(
    "argv",
    [
        ["dry", "--baseline", "no-such-ref"],
        ["calibrate", "--baseline", "no-such-ref", "--sources", "swe-rebench", *MODEL],
    ],
)
def test_a_ref_that_names_no_commit_is_refused_before_anything_is_made(argv, pkg, monkeypatch, capsys):
    monkeypatch.setattr(cli, "unfetched", lambda tasks: False)
    assert run_cli(argv) == 1
    assert capsys.readouterr().out.endswith("refusing: no-such-ref: not a commit\n")
    assert not pkg.bench.exists()


def test_idle_takes_seconds_and_a_step_count():
    assert cli.idle_arg("360/3") == {"sec": 360, "every": 3}
    for bad in ("360", "0/3", "360/0", "6m/3"):
        with pytest.raises(argparse.ArgumentTypeError):
            cli.idle_arg(bad)
