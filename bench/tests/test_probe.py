import json
from pathlib import Path

from pi_bench import cli
from pi_bench import probe
from pi_bench import runs
from pi_bench.runs import RunKey, Status, Verdict

MODEL = ["--model", "claude-opus-5-5"]
SWE = "apache__hugegraph-3037"


def session(trial: Path, messages: list[dict]) -> None:
    (trial / "agent" / "pi" / "sessions").mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({"type": "message", "message": message}) for message in messages]
    (trial / "agent" / "pi" / "sessions" / "s.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def tool(text: str) -> dict:
    return {"role": "toolResult", "content": [{"type": "text", "text": text}]}


def test_truncation_notices_count_what_tools_cut_and_not_what_the_model_writes(tmp_path):
    session(
        tmp_path,
        [
            tool("a\n[... 120 lines omitted. Full output: /tmp/pi-bash-1.log]\nz"),  # Shellmode's cap
            tool("[... 3 lines of the view omitted. Full output, with the JSON as printed: /tmp/pi-bash-2.log]"),
            tool("x\n\n[Showing lines 3001-5000 of 5000. Full output: /tmp/pi-bash-3.log]"),  # Pi's bash
            tool("x\n\n[Showing lines 1-2000 of 9000. Use offset=2001 to continue.]"),  # Pi's read
            tool("a.py\n\n[100 results limit reached. Use limit=200 for more, or refine pattern]"),  # Pi's find
            tool("all 12 lines, nothing cut"),
            {"role": "assistant", "content": [{"type": "text", "text": "[... 120 lines omitted. Full output: x]"}]},
        ],
    )
    assert probe.truncation_notices(tmp_path) == 5
    assert probe.truncation_notices(tmp_path / "no-transcript") is None


def probe_args(tmp_path: Path, *extra: str) -> list[str]:
    token = tmp_path / "token"
    token.write_text("sk-ant-oat-not-a-real-token", encoding="utf-8")
    return [
        "pi-shellmode",
        "probe",
        "cap",
        "--arms",
        "pi:default",
        "base=pi:codemode",
        "--tasks",
        f"swe-rebench:{SWE}",
        "--reps",
        "2",
        "--token-file",
        str(token),
        *MODEL,
        *extra,
    ]


def test_a_probe_plans_each_arm_on_each_task_for_each_rep_and_says_it_is_exploratory(
    tmp_path, monkeypatch, capsys, shellmode
):
    assert cli.main(probe_args(tmp_path)) == 0
    out = capsys.readouterr().out
    assert out.startswith(probe.LABEL + "\narms: default = pi:default, base = pi:codemode\n4 runs: 4 swe-rebench\n")
    assert not shellmode.runs.exists()
    plans = []
    monkeypatch.setattr(cli, "start", lambda exp, plan: plans.append((exp, plan)) or 0)
    assert cli.main(probe_args(tmp_path, "--yes")) == 0
    [(exp, plan)] = plans
    assert exp == shellmode.runs / "probe-cap"
    assert plan["kind"] == "probe" and set(plan["arms"]) == {"default", "base"}
    assert sorted((run["key"]["arm"], run["key"]["rep"]) for run in plan["runs"]) == [
        ("base", 1),
        ("base", 2),
        ("default", 1),
        ("default", 2),
    ]


def test_a_probe_refuses_arms_it_cannot_name_apart(tmp_path, capsys, shellmode):
    args = probe_args(tmp_path)
    args[args.index("base=pi:codemode")] = "default=pi:codemode"
    assert cli.main(args) == 1
    assert capsys.readouterr().out == "refusing: default: two arms have this name\n"


def trial(bench: Path, name: str, *, cost: float, turns: int, output: int, reward: float, notices: int) -> Path:
    path = bench / "runs" / name
    path.mkdir(parents=True)
    result = {
        "agent_result": {"cost_usd": cost, "n_output_tokens": output, "metadata": {"turns": turns}},
        "verifier_result": {"rewards": {"reward": reward}},
    }
    (path / "result.json").write_text(json.dumps(result), encoding="utf-8")
    session(path, [tool("[... 9 lines omitted. Full output: /tmp/f]")] * notices)
    return path


def test_the_table_shows_each_probe_arm_beside_the_reference_runs_of_the_same_task(tmp_path, capsys, shellmode):
    bench = shellmode.bench
    exp = bench / "runs" / "probe-cap"
    exp.mkdir(parents=True)
    plan = {
        "name": "probe-cap",
        "kind": "probe",
        "model": "claude-opus-5-5",
        "reps": 3,
        "reference": "ref",
        "arms": {"cap": {"extension": "pi-shellmode", "ref": "exp/cap-tail", "commit": "0123456789abcdef"}},
        "runs": [
            {
                "key": {"task": f"swe-rebench:{SWE}", "arm": "cap", "rep": rep, "model": "claude-opus-5-5"},
                "source": "swe-rebench",
                "name": SWE,
                "split": None,
            }
            for rep in (1, 2, 3)
        ],
    }
    (exp / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    ledger = []
    for rep, (cost, reward, notices) in enumerate([(0.5, 1.0, 0), (0.7, 0.0, 2), (0.9, 1.0, 4)], start=1):
        key = RunKey(f"swe-rebench:{SWE}", "cap", rep, "claude-opus-5-5")
        path = trial(
            bench,
            f"probe-cap/attempts/{rep}",
            cost=cost,
            turns=10 * rep,
            output=1000 * rep,
            reward=reward,
            notices=notices,
        )
        status = Status.SOLVED if reward else Status.UNSOLVED
        ledger += [runs.start_line(key, 1, 0.0), runs.end_line(key, 1, 0.0, Verdict(status, ""), path)]
    (exp / "ledger.jsonl").write_text("".join(json.dumps(line) + "\n" for line in ledger), encoding="utf-8")
    other = tmp_path / "other-checkout" / "bench"  # a reference in another checkout: trial dirs are relative to it
    ref_trial = trial(other, "ref/attempts/1", cost=0.25, turns=8, output=500, reward=1.0, notices=1)
    reference = {
        "task": SWE,
        "arm": "default",
        "status": "solved",
        "solved": True,
        "cost_usd": 0.25,
        "turns": 8,
        "output_tokens": 500,
        "model": "claude-opus-5-5",
        "trial_dir": ref_trial.relative_to(other).as_posix(),
    }
    (other / "runs" / "ref" / "runs.jsonl").write_text(json.dumps(reference) + "\n", encoding="utf-8")
    assert cli.main(["pi-shellmode", "probe", "cap", "--reference", str(other / "runs" / "ref")]) == 0
    out = capsys.readouterr().out
    assert out.startswith(probe.LABEL + "\n")
    assert out.endswith(
        f"| {SWE} | cap | 2/3 | $0.7000 | 20 | 2,000 | 2 |\n| {SWE} | ref:default | 1/1 | $0.2500 | 8 | 500 | 1 |\n"
    )
