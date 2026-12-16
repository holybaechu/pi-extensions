import json

import pytest

from pi_bench import cli
from pi_bench import extension
from pi_bench import suite

PALIMPSEST = extension.load("pi-palimpsest")
MODEL = ["--model", "claude-sonnet-5-5"]
IMAGE = "debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0"


@pytest.fixture(autouse=True)
def pkg(palimpsest):
    """Every command here runs pi-palimpsest's suite, with its runs, jobs, results and frozen.json in a temp dir."""
    palimpsest.bench.mkdir(parents=True)
    return palimpsest


def run_cli(argv: list[str]) -> int:
    return cli.main(["pi-palimpsest", *argv])


def test_pin_writes_every_errands_task_with_its_digests_and_keeps_every_other_source(pkg):
    kept = {"task": "t1", "source": "shellbench", "split": "heldout"}
    pkg.frozen.write_text(json.dumps({"sources": {"shellbench": {"rule": "r"}}, "tasks": [kept]}))
    assert run_cli(["pin", "errands"]) == 0
    assert run_cli(["pin", "errands"]) == 0
    frozen = json.loads(pkg.frozen.read_text(encoding="utf-8"))
    assert frozen["sources"]["shellbench"] == {"rule": "r"}
    assert frozen["sources"]["errands"]["rule"] == "every candidate in suite.toml, in the errands split; no calibration"
    assert frozen["tasks"] == [kept] + [
        {
            "task": task.name,
            "source": "errands",
            "split": "errands",
            "task_digest": cli.harbor_io.task_digest(task, pkg.suite),
            "image": IMAGE,
            "image_digest": IMAGE.split("@")[1],
        }
        for task in suite.candidates("errands", pkg.suite)
    ]


def test_ab_plans_the_pinned_errands_split_and_refuses_it_once_a_task_changes(pkg, tmp_path, capsys):
    assert run_cli(["pin", "errands"]) == 0
    (tmp_path / "prereg.md").write_text("", encoding="utf-8")
    argv = ["ab", "--baseline", "pi:default", "--split", "errands", "--prereg", str(tmp_path / "prereg.md"), *MODEL]
    capsys.readouterr()
    assert run_cli(argv) == 0
    assert "12 runs: 12 errands\n" in capsys.readouterr().out
    frozen = json.loads(pkg.frozen.read_text(encoding="utf-8"))
    frozen["tasks"][0]["task_digest"] = "sha256:0"
    pkg.frozen.write_text(json.dumps(frozen), encoding="utf-8")
    assert run_cli(argv) == 1
    assert capsys.readouterr().out.startswith(
        f"refusing: tasks changed since {pkg.frozen} pinned them\n  side-projects: task sha256:"
    )


def test_calibrate_by_default_plans_every_source_but_the_pinned_one(capsys):
    run_cli(["calibrate", "--baseline", "pi:default", *MODEL])
    planned = [line.partition(":")[0] for line in capsys.readouterr().out.splitlines() if " candidates" in line]
    assert planned == [source for source in suite.sources(PALIMPSEST.suite) if source != "errands"]


@pytest.mark.parametrize("argv", [["pin", "shellbench"], ["freeze", "--sources", "errands"]])
def test_freeze_takes_only_calibrated_sources_and_pin_only_a_pinned_one(argv, capsys):
    with pytest.raises(SystemExit) as exit:
        run_cli(argv)
    assert exit.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_smoke_without_yes_prints_the_plan_and_its_cost_and_runs_nothing(pkg, monkeypatch, capsys):
    def no_model_calls(*args, **kwargs):
        raise AssertionError("smoke started something without --yes")

    monkeypatch.setattr(cli.harbor_io, "run_job", no_model_calls)
    monkeypatch.setattr(cli, "token_file", no_model_calls)
    monkeypatch.setattr(cli.pack, "pack", no_model_calls)
    assert run_cli(["smoke", "--models", "claude-sonnet-5-5", "claude-fable-5-2"]) == 0
    out = capsys.readouterr().out
    assert "  claude-sonnet-5-5    at most $0.95\n  claude-fable-5-2     at most $3.80\n" in out
    assert "cost: at most $4.75," in out and out.endswith("Nothing started. Add --yes to run.\n")
    assert list(pkg.bench.iterdir()) == []


SMOKE_SESSION = [
    {"type": "message", "id": "u1", "message": {"role": "user"}},
    {
        "type": "message",
        "id": "a1",
        "message": {
            "role": "assistant",
            "stopReason": "toolUse",
            "usage": {"input": 10, "cacheRead": 0, "cacheWrite": 20_000},
        },
    },
    {"type": "message", "id": "r1", "message": {"role": "toolResult"}},
    {
        "type": "message",
        "id": "a2",
        "message": {
            "role": "assistant",
            "stopReason": "toolUse",
            "usage": {"input": 10, "cacheRead": 20_000, "cacheWrite": 500},
        },
    },
    {"type": "message", "id": "r2", "message": {"role": "toolResult"}},
    {"type": "context_edit", "id": "e1", "targetId": "r1", "replacement": None},
]


def smoke_trial(job_dir, session_entries, result):
    trial = job_dir / "smoke__abc"
    (trial / "agent" / "pi" / "sessions").mkdir(parents=True)
    (trial / "result.json").write_text(json.dumps(result), encoding="utf-8")
    (trial / "agent" / "pi" / "sessions" / "s.jsonl").write_text(
        "".join(json.dumps(entry) + "\n" for entry in session_entries), encoding="utf-8"
    )


def test_a_smoke_row_passes_an_edit_that_later_requests_replay_and_the_report_shows_each_error(pkg):
    late_400 = {
        "type": "message",
        "id": "a3",
        "message": {
            "role": "assistant",
            "stopReason": "error",
            "errorMessage": '400 {"error":{"message":"thinking blocks | cannot be modified"}}\nmore',
        },
    }
    result = {"agent_result": {"cost_usd": 0.0412, "metadata": {"turns": 3}}}
    smoke_trial(
        pkg.jobs / "passed",
        [
            *SMOKE_SESSION,
            {
                "type": "message",
                "id": "a3",
                "message": {"role": "assistant", "stopReason": "stop", "usage": {"input": 10, "cacheRead": 20_400}},
            },
        ],
        result,
    )
    smoke_trial(
        pkg.jobs / "failed",
        [*SMOKE_SESSION, late_400],
        result | {"exception_info": {"exception_type": "PiRunError", "exception_message": "400 thinking"}},
    )
    passed = cli.smoke_row("claude-sonnet-5-5", pkg.jobs / "passed", pkg)
    failed = cli.smoke_row("claude-fable-5-2", pkg.jobs / "failed", pkg)
    assert passed == {
        "model": "claude-sonnet-5-5",
        "verdict": "PASS",
        "edits": 1,
        "undos": 0,
        "request_errors": [],
        "turns": 3,
        "cost_usd": 0.0412,
        "peak_prompt_tokens": 20_510,
        "trial_error": None,
        "trial_dir": "jobs/passed/smoke__abc",
    }
    assert failed["verdict"] == "FAIL: 1 failed request after the first edit"
    assert failed["request_errors"] == ['400 {"error":{"message":"thinking blocks | cannot be modified"}}']
    assert failed["trial_error"] == "PiRunError: 400 thinking"
    text = cli.smoke_md(
        {
            "name": "smoke-1",
            "pi": "1.10.0",
            "rows": [passed, failed],
            "candidate": {"ref": "worktree", "commit": "0" * 40, "tree": "1" * 40},
        }
    )
    assert "| claude-sonnet-5-5 | PASS | 1 | 0 | 0 | 3 | $0.0412 |\n" in text
    assert (
        "| claude-fable-5-2 | FAIL: 1 failed request after the first edit | 1 | 0 | "
        '1<br>400 {"error":{"message":"thinking blocks \\| cannot be modified"}} | 3 | $0.0412 |\n'
    ) in text
    assert text.endswith("**Trial errors:**\n- claude-fable-5-2: PiRunError: 400 thinking\n")


def test_a_package_with_no_smoke_task_refuses_the_smoke(capsys):
    assert cli.main(["pi-shellmode", "smoke", "--models", "claude-sonnet-5-5"]) == 1
    assert capsys.readouterr().out == "refusing: pi-shellmode has no smoke task\n"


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


def test_the_long_tier_freezes_only_from_stock_pi_calibrations(pkg, capsys):
    calibration(pkg.runs, "c-stock", {"pi": "default", "settings": {}, "exposure": None}, "terminal-bench-science")
    calibration(
        pkg.runs, "c-ref", {"extension": "pi-palimpsest", "ref": "main", "commit": "0" * 40}, "terminal-bench-science"
    )
    assert run_cli(["freeze", "c-stock", "c-ref"]) == 1
    assert capsys.readouterr().out == (
        "refusing: terminal-bench-science freeze from pi:default calibrations only, "
        "and these ran another baseline: c-ref\n"
    )
