import json
import os
import subprocess

import pytest

import cli
import pack
import suite
from cli import pick, prompt_size_line
from suite import Task

MODEL = ["--model", "claude-sonnet-5-5"]
UNFETCHED = {"source": "shellbench", "task": "no-such-task", "split": "heldout", "task_digest": "sha256:0",
             "image": None, "image_digest": None}


def test_the_prompt_size_line_shows_both_arms_and_the_signed_difference():
    line = prompt_size_line("shellbench:t1", {"baseline": ("main", 41_210), "candidate": ("worktree", 39_877)})
    assert line == ("shellbench:t1: baseline main 41,210 chars, candidate worktree 39,877 chars, "
                    "candidate - baseline -1,333 chars")


def test_an_arm_that_sent_no_request_shows_a_dash_instead_of_failing_the_report():
    line = prompt_size_line("swe-rebench:t2", {"baseline": ("main", None), "candidate": ("worktree", 39_877)})
    assert line == ("swe-rebench:t2: baseline main - chars, candidate worktree 39,877 chars, "
                    "candidate - baseline - chars")


def test_the_prompt_size_line_shows_every_arm_and_the_candidate_less_each_baseline():
    line = prompt_size_line("shellbench:t1", {"released": ("main", 12_000), "default": ("pi:default", None),
                                              "candidate": ("worktree", 39_877)})
    assert line == ("shellbench:t1: released main 12,000 chars, default pi:default - chars, "
                    "candidate worktree 39,877 chars, candidate - released +27,877 chars, candidate - default - chars")


def test_ab_picks_one_split_and_only_the_named_sources():
    tasks = [{"task": "a", "split": "heldout", "source": "automationbench"},
             {"task": "b", "split": "heldout", "source": "shellbench"},
             {"task": "c", "split": "dev", "source": "automationbench"}]
    assert [t["task"] for t in pick(tasks, "heldout", ["automationbench"])] == ["a"]
    assert [t["task"] for t in pick(tasks, "heldout", None)] == ["a", "b"]


def ab_argv(tmp_path, monkeypatch, tasks):
    monkeypatch.setattr(cli, "FROZEN", tmp_path / "frozen.json")
    (tmp_path / "frozen.json").write_text(json.dumps({"tasks": tasks}), encoding="utf-8")
    (tmp_path / "prereg.md").write_text("", encoding="utf-8")
    return ["ab", "--baseline", "pi:default", "--split", "heldout", "--prereg", str(tmp_path / "prereg.md"), *MODEL]


@pytest.mark.parametrize("baselines, refusal", [
    (["pi:nope"], "pi:nope: no such preset; known: pi:default"),
    (["main", "pi:default"], "main: with several baselines, name each one as name=spec"),
    (["a=main", "a=pi:default"], "a: two baselines have this name"),
    (["candidate=main"], "candidate: an arm name matches [a-z][a-z0-9-]* and is not candidate"),
    (["no-such-ref-x7"], "no-such-ref-x7: not a commit; a git ref needs one, and only `worktree` packs without"),
])
def test_ab_refuses_baselines_it_cannot_name_or_run_before_anything_else(tmp_path, monkeypatch, capsys, baselines,
                                                                          refusal):
    argv = ab_argv(tmp_path, monkeypatch, [UNFETCHED])
    assert cli.main([*argv, "--baseline", *baselines]) == 1
    assert capsys.readouterr().out == f"refusing: {refusal}\n"


def test_a_stock_arm_plans_its_preset_and_settings_and_packs_nothing(tmp_path):
    assert cli.plan_arms(tmp_path, {"default": "pi:default"}) == {"default": {"pi": "default", "settings": {}}}
    assert list(tmp_path.iterdir()) == []


def test_with_one_baseline_the_arms_take_turns_going_first_as_before():
    orders = [cli.arm_order(["candidate", "baseline"], index, rep) for rep in (1, 2) for index in range(3)]
    assert orders == [["baseline", "candidate"], ["candidate", "baseline"], ["baseline", "candidate"],
                      ["candidate", "baseline"], ["baseline", "candidate"], ["candidate", "baseline"]]


def test_with_two_baselines_each_arm_goes_first_once_in_three_tasks_and_once_in_three_reps():
    arms = ["candidate", "released", "default"]
    assert [cli.arm_order(arms, index, 1) for index in range(3)] == [
        ["released", "default", "candidate"], ["default", "candidate", "released"],
        ["candidate", "released", "default"]]
    assert [cli.arm_order(arms, 0, rep)[0] for rep in (1, 2, 3)] == ["released", "default", "candidate"]


def test_ab_refuses_a_pick_with_no_frozen_tasks(tmp_path, monkeypatch, capsys):
    argv = ab_argv(tmp_path, monkeypatch, [UNFETCHED])
    assert cli.main([*argv, "--sources", "automationbench"]) == 1
    assert capsys.readouterr().out == "no heldout tasks from automationbench in bench/frozen.json\n"


def test_ab_refuses_frozen_tasks_that_are_not_fetched(tmp_path, monkeypatch, capsys):
    assert cli.main(ab_argv(tmp_path, monkeypatch, [UNFETCHED])) == 1
    assert capsys.readouterr().out == "not fetched: no-such-task. Run `fetch` first.\n"


def test_calibrate_plans_a_task_or_source_named_twice_once(capsys):
    swe = suite.candidates("swe-rebench")
    assert cli.main(["calibrate", *MODEL, "--tasks", swe[0].key, swe[0].key]) == 0
    assert capsys.readouterr().out.startswith("1 runs: 1 swe-rebench\n")
    assert cli.main(["calibrate", *MODEL, "--sources", "swe-rebench", "swe-rebench"]) == 0
    assert capsys.readouterr().out.startswith(f"swe-rebench: {len(swe)} candidates\n{len(swe)} runs: ")


def test_a_missing_token_file_ends_the_launch_with_a_message(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "RUNS", tmp_path / "runs")
    key = suite.candidates("swe-rebench")[0].key
    with pytest.raises(SystemExit, match="cannot read the token file"):
        cli.main(["calibrate", *MODEL, "--tasks", key, "--yes", "--token-file", str(tmp_path / "missing")])
    assert not (tmp_path / "runs").exists()


def test_oracle_names_only_names_that_match_no_candidate(capsys):
    assert cli.main(["oracle", "shellbench", "--only", "no-such-task"]) == 1
    assert capsys.readouterr().out == "not shellbench candidates: no-such-task\n"


def test_oracle_prints_a_dash_for_a_missing_result_and_an_unknown_image(tmp_path, capsys):
    assert cli.print_oracle(tmp_path, [Task("swe-rebench", "no-such-task")], verified=True) == 1
    assert capsys.readouterr().out == f"  {'no-such-task':45} {'MISSING':24} wall -  image - MB compressed  -\n"


def test_oracle_names_the_steps_a_multi_step_task_failed(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.harbor_io, "image_size_mb", lambda image: None)
    (tmp_path / "side-projects__abc").mkdir()
    steps = [{"step_name": name, "verifier_result": {"rewards": {"reward": reward}}}
             for name, reward in (("ledger-crash", 1.0), ("base-url", 0.0), ("crash-log", 1.0), ("dry-run", 0.0))]
    (tmp_path / "side-projects__abc" / "result.json").write_text(json.dumps(
        {"task_name": "side-projects", "verifier_result": {"rewards": {"reward": 0.5}}, "step_results": steps}))
    assert cli.print_oracle(tmp_path, [Task("errands", "side-projects")], verified=True) == 1
    assert "FAIL reward=0.5 (base-url, dry-run)" in capsys.readouterr().out


IMAGE = "debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0"


def test_pin_writes_every_errands_task_with_its_digests_and_keeps_every_other_source(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "FROZEN", tmp_path / "frozen.json")
    kept = {"task": "t1", "source": "shellbench", "split": "heldout"}
    (tmp_path / "frozen.json").write_text(json.dumps({"sources": {"shellbench": {"rule": "r"}}, "tasks": [kept]}))
    assert cli.main(["pin", "errands"]) == 0
    assert cli.main(["pin", "errands"]) == 0
    frozen = json.loads((tmp_path / "frozen.json").read_text(encoding="utf-8"))
    assert frozen["sources"]["shellbench"] == {"rule": "r"}
    assert frozen["sources"]["errands"]["rule"] == "every candidate in suite.toml, in the errands split; no calibration"
    assert frozen["tasks"] == [kept] + [
        {"task": task.name, "source": "errands", "split": "errands", "task_digest": cli.harbor_io.task_digest(task),
         "image": IMAGE, "image_digest": IMAGE.split("@")[1]} for task in suite.candidates("errands")]


def test_ab_plans_the_pinned_errands_split_and_refuses_it_once_a_task_changes(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "FROZEN", tmp_path / "frozen.json")
    assert cli.main(["pin", "errands"]) == 0
    (tmp_path / "prereg.md").write_text("", encoding="utf-8")
    argv = ["ab", "--baseline", "pi:default", "--split", "errands", "--prereg", str(tmp_path / "prereg.md"), *MODEL]
    capsys.readouterr()
    assert cli.main(argv) == 0
    assert "12 runs: 12 errands\n" in capsys.readouterr().out
    frozen = json.loads((tmp_path / "frozen.json").read_text(encoding="utf-8"))
    frozen["tasks"][0]["task_digest"] = "sha256:0"
    (tmp_path / "frozen.json").write_text(json.dumps(frozen), encoding="utf-8")
    assert cli.main(argv) == 1
    assert capsys.readouterr().out.startswith("refusing: tasks changed since the freeze\n  side-projects: task sha256:")


def test_calibrate_by_default_plans_every_source_but_the_pinned_one(capsys):
    cli.main(["calibrate", *MODEL])
    planned = [line.partition(":")[0] for line in capsys.readouterr().out.splitlines() if " candidates" in line]
    assert planned == [source for source in suite.SOURCES if source != "errands"]


@pytest.mark.parametrize("argv", [["pin", "shellbench"], ["freeze", "--sources", "errands"]])
def test_freeze_takes_only_calibrated_sources_and_pin_only_a_pinned_one(argv, capsys):
    with pytest.raises(SystemExit) as exit:
        cli.main(argv)
    assert exit.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_a_named_experiment_that_does_not_exist_exits_with_a_message(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "RUNS", tmp_path)
    (tmp_path / "night").mkdir()
    for name in ("night", "nope"):
        with pytest.raises(SystemExit, match=f"^{name}: no such experiment under bench/runs$"):
            cli.main(["stop", name])
    assert list(tmp_path.rglob("*")) == [tmp_path / "night"]


def test_the_default_experiment_is_the_newest_launched_not_the_last_touched(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "RUNS", tmp_path)
    for name, launched in (("c1", 1000), ("c2", 2000)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plan.json").write_text("{}", encoding="utf-8")
        os.utime(tmp_path / name / "plan.json", (launched, launched))
        os.utime(tmp_path / name, (launched, launched))
    os.utime(tmp_path / "c1", (3000, 3000))  # a first report written in c1
    assert cli.main(["stop"]) == 0
    assert capsys.readouterr().out.startswith("c2: asked the supervisor to stop")


def repo_at(tmp_path, monkeypatch, *, commit: bool):
    """A package repo with every file shipped but docs/, committed or not, then edited; pack reads it."""
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "docs").mkdir()
    (tmp_path / "gitconfig").write_text("")
    isolated = {**os.environ, "GIT_CONFIG_GLOBAL": str(tmp_path / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}

    def git(*args):
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=isolated)

    git("init", "-q")
    files = {"package.json": json.dumps({"name": "pi-palimpsest", "files": ["src", "README.md"]}) + "\n",
             "src/index.ts": "export {};\n", "README.md": "# a\n", "docs/notes.md": "a\n"}
    for path, text in files.items():
        (repo / path).write_bytes(text.encode())
    if commit:
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
    (repo / "README.md").write_bytes(b"# readme changed\n")
    (repo / "docs" / "notes.md").write_bytes(b"notes changed\n")
    (repo / "src" / "new.ts").write_bytes(b"export {};\n")
    monkeypatch.setattr(pack, "REPO", repo)


def test_the_worktree_diff_stat_covers_every_shipped_file_untracked_ones_too(tmp_path, monkeypatch):
    repo_at(tmp_path, monkeypatch, commit=True)
    stat = cli.plan_arms(tmp_path / "exp", {"candidate": pack.WORKTREE})["candidate"]["diff_stat"]
    assert "README.md" in stat and "src/new.ts" in stat and "docs" not in stat


def test_before_the_first_commit_the_worktree_plans_with_its_tree_and_no_commit(tmp_path, monkeypatch, capsys):
    repo_at(tmp_path, monkeypatch, commit=False)
    arm = cli.plan_arms(tmp_path / "exp", {"candidate": pack.WORKTREE})["candidate"]
    assert arm["commit"] is None and len(arm["tree"]) == 40
    assert arm["diff_stat"] == "(no commit yet; the package is the working tree)"
    assert cli.arm_line("candidate", arm).startswith(f"candidate: worktree (no commit, tree {arm['tree'][:12]})")
    with pytest.raises(ValueError, match="^HEAD: not a commit"):
        cli.plan_arms(tmp_path / "exp", {"baseline": "HEAD"})


def test_smoke_without_yes_prints_the_plan_and_its_cost_and_runs_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "JOBS", tmp_path / "jobs")
    monkeypatch.setattr(cli, "RESULTS", tmp_path / "results")

    def no_model_calls(*args, **kwargs):
        raise AssertionError("smoke started something without --yes")

    monkeypatch.setattr(cli.harbor_io, "run_job", no_model_calls)
    monkeypatch.setattr(cli, "token_file", no_model_calls)
    monkeypatch.setattr(cli.pack, "pack", no_model_calls)
    assert cli.main(["smoke", "--models", "claude-sonnet-5-5", "claude-fable-5-2"]) == 0
    out = capsys.readouterr().out
    assert "  claude-sonnet-5-5    at most $0.95\n  claude-fable-5-2     at most $3.80\n" in out
    assert "cost: at most $4.75," in out and out.endswith("Nothing started. Add --yes to run.\n")
    assert list(tmp_path.iterdir()) == []


SMOKE_SESSION = [
    {"type": "message", "id": "u1", "message": {"role": "user"}},
    {"type": "message", "id": "a1", "message": {"role": "assistant", "stopReason": "toolUse",
                                                "usage": {"input": 10, "cacheRead": 0, "cacheWrite": 20_000}}},
    {"type": "message", "id": "r1", "message": {"role": "toolResult"}},
    {"type": "message", "id": "a2", "message": {"role": "assistant", "stopReason": "toolUse",
                                                "usage": {"input": 10, "cacheRead": 20_000, "cacheWrite": 500}}},
    {"type": "message", "id": "r2", "message": {"role": "toolResult"}},
    {"type": "context_edit", "id": "e1", "targetId": "r1", "replacement": None},
]


def smoke_trial(job_dir, session_entries, result):
    trial = job_dir / "smoke__abc"
    (trial / "agent" / "pi" / "sessions").mkdir(parents=True)
    (trial / "result.json").write_text(json.dumps(result), encoding="utf-8")
    (trial / "agent" / "pi" / "sessions" / "s.jsonl").write_text(
        "".join(json.dumps(entry) + "\n" for entry in session_entries), encoding="utf-8")


def test_a_smoke_row_passes_an_edit_that_later_requests_replay_and_the_report_shows_each_error(tmp_path,
                                                                                             monkeypatch):
    monkeypatch.setattr(cli, "BENCH", tmp_path)
    late_400 = {"type": "message", "id": "a3", "message": {
        "role": "assistant", "stopReason": "error",
        "errorMessage": '400 {"error":{"message":"thinking blocks | cannot be modified"}}\nmore'}}
    result = {"agent_result": {"cost_usd": 0.0412, "metadata": {"turns": 3}}}
    smoke_trial(tmp_path / "passed", [*SMOKE_SESSION, {"type": "message", "id": "a3", "message": {
        "role": "assistant", "stopReason": "stop", "usage": {"input": 10, "cacheRead": 20_400}}}], result)
    smoke_trial(tmp_path / "failed", [*SMOKE_SESSION, late_400], result | {
        "exception_info": {"exception_type": "PiRunError", "exception_message": "400 thinking"}})
    passed, failed = cli.smoke_row("claude-sonnet-5-5", tmp_path / "passed"), cli.smoke_row("claude-fable-5-2",
                                                                                              tmp_path / "failed")
    assert passed | {"trial_dir": None} == {
        "model": "claude-sonnet-5-5", "verdict": "PASS", "edits": 1, "undos": 0, "request_errors": [], "turns": 3,
        "cost_usd": 0.0412, "peak_prompt_tokens": 20_510, "trial_error": None, "trial_dir": None}
    assert failed["verdict"] == "FAIL: 1 failed request after the first edit"
    assert failed["request_errors"] == ['400 {"error":{"message":"thinking blocks | cannot be modified"}}']
    assert failed["trial_error"] == "PiRunError: 400 thinking"
    text = cli.smoke_md({"name": "smoke-1", "pi": "1.7.0", "rows": [passed, failed],
                         "candidate": {"palimpsest": "worktree", "commit": "0" * 40, "tree": "1" * 40}})
    assert "| claude-sonnet-5-5 | PASS | 1 | 0 | 0 | 3 | $0.0412 |\n" in text
    assert ('| claude-fable-5-2 | FAIL: 1 failed request after the first edit | 1 | 0 | '
            '1<br>400 {"error":{"message":"thinking blocks \\| cannot be modified"}} | 3 | $0.0412 |\n') in text
    assert text.endswith("**Trial errors:**\n- claude-fable-5-2: PiRunError: 400 thinking\n")


def calibration(runs_dir, name, baseline, source):
    (runs_dir / name).mkdir(parents=True)
    plan = {"name": name, "kind": "calibrate", "model": "claude-sonnet-5-5", "arms": {"baseline": baseline},
            "runs": [{"key": {"task": f"{source}:t", "arm": "baseline", "rep": 1, "model": "m"}, "source": source,
                      "name": "t", "split": None}]}
    (runs_dir / name / "plan.json").write_text(json.dumps(plan), encoding="utf-8")


def test_the_long_tier_freezes_only_from_stock_pi_calibrations(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "RUNS", tmp_path)
    calibration(tmp_path, "c-stock", {"pi": "default", "settings": {}}, "terminal-bench-science")
    calibration(tmp_path, "c-ref", {"palimpsest": "main", "commit": "0" * 40}, "terminal-bench-science")
    assert cli.main(["freeze", "c-stock", "c-ref"]) == 1
    assert capsys.readouterr().out == ("refusing: terminal-bench-science freeze from pi:default calibrations only, "
                                       "and these ran another baseline: c-ref\n")
