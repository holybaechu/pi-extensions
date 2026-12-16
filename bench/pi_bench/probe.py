"""An exploratory look at a few tasks: each arm's runs next to the same tasks' runs in a reference experiment.

A probe has no pre-registration and no split, so its table is a hint for what to pre-register, not a result.
"""

from __future__ import annotations

import json
import re
import statistics
from dataclasses import dataclass
from pathlib import Path

from pi_bench import harbor_io
from pi_bench import report
from pi_bench.arms import describe
from pi_bench.report import GRADED, money

LABEL = "EXPLORATORY probe: not a pre-registered result. Use it to choose what to pre-register, not to claim a win."
# What the model sees when a tool cuts its output: Shellmode's cap, Pi's bash and read tools ("[Showing lines ...]",
# "[Showing last ... of line ...]"), Pi's grep, find and ls ("... limit reached"), and Pi's byte cut.
TRUNCATION = re.compile(
    r"\[\.\.\. \d+ (?:lines?|bytes) (?:of the view )?omitted"
    r"|\[Showing (?:lines \d+-\d+ of \d+|last \S+ of line \d+)"
    r"|\b(?:results|matches|entries|\d+(?:\.\d+)?[KM]?B) limit reached"
)


def truncation_notices(trial: Path) -> int | None:
    """Truncation notices in the tool results of the run's Pi transcript; None with no transcript."""
    sessions = harbor_io.sessions(trial, harbor_io.read_json(trial / "result.json") or {})
    if not sessions:
        return None
    count = 0
    for session in sessions:
        for line in session.read_text(encoding="utf-8", errors="replace").splitlines():
            message = json.loads(line).get("message") if line.strip() else None
            if isinstance(message, dict) and message.get("role") == "toolResult":
                count += sum(
                    len(TRUNCATION.findall(part.get("text", "")))
                    for part in message.get("content") or []
                    if isinstance(part, dict)
                )
    return count


def experiment_records(exp: Path) -> tuple[list[dict], Path]:
    """An experiment's records, and the bench dir their trial_dir paths are relative to: the one holding its runs/ or
    results/ dir.

    Reads runs.jsonl where `report` wrote one, as for a committed result or another checkout's experiment, and
    else reads the experiment's ledger.
    """
    if (exp / "runs.jsonl").is_file():
        lines = (exp / "runs.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()], exp.parent.parent
    return report.records(exp), exp.parent.parent


def find_reference(spec: str, runs_dir: Path, results_dir: Path) -> Path:
    for path in (Path(spec), runs_dir / spec, results_dir / spec):
        if (path / "runs.jsonl").is_file() or (path / "plan.json").is_file():
            return path.resolve()
    raise SystemExit(f"{spec}: no experiment there, under {runs_dir} or under {results_dir}")


@dataclass(frozen=True)
class Row:
    task: str
    arm: str
    runs: int  # graded: solved or unsolved
    solved: int
    pending: int  # not graded yet, or given up
    cost: float | None
    turns: float | None
    output_tokens: float | None
    truncations: float | None  # median over graded runs whose transcript is here


def median(values: list) -> float | None:
    values = [value for value in values if value is not None]
    return statistics.median(values) if values else None


def rows(recs: list[dict], bench: Path, tasks: list[str], arm_prefix: str = "") -> list[Row]:
    out = []
    for task in tasks:
        for arm in dict.fromkeys(r["arm"] for r in recs if r["task"] == task):
            mine = [r for r in recs if r["task"] == task and r["arm"] == arm]
            graded = [r for r in mine if r["status"] in GRADED]
            out.append(
                Row(
                    task,
                    arm_prefix + arm,
                    len(graded),
                    sum(bool(r.get("solved")) for r in graded),
                    len(mine) - len(graded),
                    median([r.get("cost_usd") for r in graded]),
                    median([r.get("turns") for r in graded]),
                    median([r.get("output_tokens") for r in graded]),
                    median(
                        [truncation_notices(bench / r["trial_dir"]) if r.get("trial_dir") else None for r in graded]
                    ),
                )
            )
    return out


def number(value: float | None) -> str:
    return "-" if value is None else f"{value:,.0f}" if value >= 100 or value == int(value) else f"{value:.1f}"


def table(plan: dict, recs: list[dict], bench: Path, reference: tuple[str, list[dict], Path] | None) -> str:
    """The probe's table; its records' trial_dir paths are relative to bench."""
    tasks = list(dict.fromkeys(run["name"] for run in plan["runs"]))
    found = rows(recs, bench, tasks)
    lines = [
        LABEL,
        "",
        f"{plan['name']} on {plan['model']}, {plan['reps']} reps; arms: "
        + ", ".join(f"{arm} = {describe(info)}" for arm, info in plan["arms"].items()),
    ]
    if reference:
        name, ref_recs, bench = reference
        ref_models = sorted({r["model"] for r in ref_recs if r["task"] in tasks})
        lines.append(
            f"reference: {name}" + (f" on {', '.join(ref_models)}" if ref_models else "") + "; its rows are marked ref:"
        )
        found += rows(ref_recs, bench, tasks, "ref:")
    lines += [
        "",
        "| task | arm | solved | median cost | median turns | median output tokens | median truncation notices |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in sorted(found, key=lambda row: tasks.index(row.task)):
        pending = f" ({row.pending} not graded)" if row.pending else ""
        lines.append(
            f"| {row.task} | {row.arm} | {row.solved}/{row.runs}{pending} | {money(row.cost)} | "
            f"{number(row.turns)} | {number(row.output_tokens)} | {number(row.truncations)} |"
        )
    return "\n".join(lines) + "\n"
