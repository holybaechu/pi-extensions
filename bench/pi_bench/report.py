from __future__ import annotations

import json
import math
import os
import random
import re
import statistics
import tempfile
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

from pi_bench import harbor_io
from pi_bench import runs
from pi_bench import session
from pi_bench import stats
from pi_bench.arms import BASELINE, CANDIDATE, describe
from pi_bench.runs import RunKey, Status
from pi_bench.extension import REPO
from pi_bench.suite import PLAIN_TASKS, Selection

FREEZE_SEED = 20261205
GRADED = ("solved", "unsolved")


def scrub(text: str) -> str:
    """The repo root as `.` and the home directory as `~`, in either slash style, so no host path is committed. On
    Windows the temp dir becomes `<tmp>` first, since Windows may spell it in 8.3 form, which home misses. Elsewhere it
    is left alone: /tmp is also the task container's."""
    roots = [(REPO, "."), (Path.home(), "~")]
    if os.name == "nt":
        roots.insert(1, (Path(tempfile.gettempdir()), "<tmp>"))
    for path, short in roots:
        pattern = r"[\\/]+".join(map(re.escape, path.as_posix().split("/")))
        text = re.sub(
            r"(?<![\w.-])" + pattern + r"(?![\w-]|\.[\w.-])", short, text, flags=re.IGNORECASE if os.name == "nt" else 0
        )
    return text


def record(run: dict, attempt: runs.Attempt | None, n_attempts: int, bench: Path) -> dict:
    """One run's record; its trial_dir is relative to the bench dir that holds the experiment's runs/."""
    key = RunKey(**run["key"])
    rec = {
        "task": run["name"],
        "source": run["source"],
        "split": run.get("split"),
        "arm": key.arm,
        "rep": key.rep,
        "model": key.model,
        "attempts": n_attempts,
        "status": (attempt.status if attempt else Status.INCOMPLETE).value,
        "error": None
        if attempt and attempt.status in runs.FINAL
        else (scrub(attempt.reason) if attempt else "never ran"),
    }
    trial = Path(attempt.trial_dir) if attempt and attempt.trial_dir else None
    result = harbor_io.read_json(trial / "result.json") if trial else None
    if not result:
        return rec
    judge = harbor_io.read_json(trial / "verifier" / "judge" / "judge-usage.json") or {}
    return (
        rec
        | measured(trial, result)
        | {
            "solved": attempt.status is Status.SOLVED,
            "reward": ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward"),
            "judge_cost_usd": judge.get("cost_usd"),
            "judge_input_tokens": judge.get("input_tokens"),
            "judge_output_tokens": judge.get("output_tokens"),
            "trial_dir": trial.resolve().relative_to(bench.resolve()).as_posix(),
        }
    )


def total(values) -> float | None:
    present = [value for value in values if value is not None]
    return sum(present) if present else None


def measured(trial: Path, result: dict) -> dict:
    """A trial's tokens, cost and time, its Pi session's peak prompt, context edits, undos and failed requests, and
    its handoff note's grade. A multi-step trial counts each step's own requests once, and its session, which every step
    continues, once."""
    contexts = harbor_io.agent_contexts(result)
    metadata = [context.get("metadata") or {} for context in contexts]
    total_in = total(context.get("n_input_tokens") for context in contexts) or 0
    cache_read = total(context.get("n_cache_tokens") for context in contexts) or 0
    cache_write = total(meta.get("cache_write_tokens") for meta in metadata) or 0
    pi = session.read(harbor_io.sessions(trial, result))
    return {
        "input_tokens": total_in - cache_read - cache_write,
        "cache_read_tokens": cache_read,
        "cache_write_tokens": cache_write,
        "output_tokens": total(context.get("n_output_tokens") for context in contexts),
        "cost_usd": total(context.get("cost_usd") for context in contexts),
        "wall_sec": harbor_io.seconds(result.get("started_at"), result.get("finished_at")),
        "agent_sec": harbor_io.agent_seconds(result),
        "turns": total(meta.get("turns") for meta in metadata),
        "peak_prompt_tokens": pi.peak_prompt_tokens,
        "edits": pi.edits,
        "edit_rewrite_tokens": pi.edit_rewrite_tokens,
        "undos": pi.undos,
        "request_errors": [asdict(error) | {"message": scrub(error.message)} for error in pi.request_errors],
        "handoff": next((meta["handoff"] for meta in reversed(metadata) if "handoff" in meta), None),
        "settings": next((meta["settings"] for meta in reversed(metadata) if "settings" in meta), None),
    }


def records(exp: Path) -> list[dict]:
    plan = json.loads((exp / "plan.json").read_text(encoding="utf-8"))
    ledger = runs.read_ledger(exp / "ledger.jsonl")
    out = []
    for run in plan["runs"]:
        attempts = ledger.get(RunKey(**run["key"]), [])
        attempt = runs.final(attempts) or (attempts[-1] if attempts else None)
        rec = record(run, attempt, len(attempts), exp.parent.parent)
        # Only where the plan names them and the source has both builds, so a row says which build its task ran as.
        if "tool_schemas" in plan and run["source"] in PLAIN_TASKS:
            rec["tool_schemas"] = plan["tool_schemas"]
        out.append(rec)
    return out


def money(value: float | None) -> str:
    return "-" if value is None else f"${value:.4f}"


@dataclass(frozen=True)
class Comparison:
    """The candidate against one baseline over some tasks: the rule's Primary and Gate, then secondary numbers."""

    tasks: list[str]
    primary: stats.Primary | None
    gate: stats.Gate
    agent_sec_ratio: float | None
    turns_ratio: float | None
    candidate_cost_per_solved: float | None
    baseline_cost_per_solved: float | None


def task_ratio(candidate: list[dict], baseline: list[dict], field: str) -> float | None:
    """Geomean over tasks of median candidate over median baseline of a run field, the shape R has for cost.
    A task counts when both arms recorded a positive value; None when no task does."""
    by_task: dict[str, tuple[list[float], list[float]]] = defaultdict(lambda: ([], []))
    for side, arm_runs in enumerate((candidate, baseline)):
        for r in arm_runs:
            if (r.get(field) or 0) > 0:
                by_task[r["task"]][side].append(r[field])
    logs = [math.log(statistics.median(c) / statistics.median(b)) for c, b in by_task.values() if c and b]
    return math.exp(statistics.fmean(logs)) if logs else None


def cost_per_solved(arm_runs: list[dict]) -> float | None:
    """An arm's agent cost over its solved runs, among the runs that recorded a cost."""
    costed = [r for r in arm_runs if r.get("cost_usd")]
    solved = sum(r["status"] == "solved" for r in costed)
    return sum(r["cost_usd"] for r in costed) / solved if solved else None


def compare(graded: list[dict], baseline: str) -> Comparison:
    graded = [r for r in graded if r["arm"] in (CANDIDATE, baseline)]
    costs: dict[str, stats.ArmCosts] = defaultdict(lambda: stats.ArmCosts([], []))
    for r in graded:
        if r.get("cost_usd"):
            arms = costs[r["task"]]
            (arms.candidate if r["arm"] == CANDIDATE else arms.baseline).append(r["cost_usd"])
    paired = {task: arms for task, arms in costs.items() if arms.candidate and arms.baseline}
    solved_by = {(r["task"], r["rep"], r["arm"]): r["status"] == "solved" for r in graded}
    gate = stats.gate(
        stats.ArmSolved(solved, solved_by[(task, rep, baseline)])
        for (task, rep, arm), solved in solved_by.items()
        if arm == CANDIDATE and (task, rep, baseline) in solved_by
    )
    candidate = [r for r in graded if r["arm"] == CANDIDATE]
    base = [r for r in graded if r["arm"] == baseline]
    return Comparison(
        sorted({r["task"] for r in graded}),
        stats.primary(paired) if paired else None,
        gate,
        task_ratio(candidate, base, "agent_sec"),
        task_ratio(candidate, base, "turns"),
        cost_per_solved(candidate),
        cost_per_solved(base),
    )


def ratio(value: float | None) -> str:
    return "-" if value is None else f"{value:.3f}"


def tokens(value: float | None) -> str:
    return "-" if value is None else f"{round(value):,}"


HANDOFFS = ("ok", "missing", "malformed")


def arm_lines(arms: list[str], recs: list[dict]) -> list[str]:
    """Per arm, over every run that left a session: the median peak prompt, and the context edits, the cache the
    requests after them wrote again, the undos and failed requests its sessions hold. The handoff column counts each
    handoff note's grade."""
    lines = [
        "| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff "
        + " / ".join(HANDOFFS)
        + " |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for arm in arms:
        ran = [r for r in recs if r["arm"] == arm and r.get("peak_prompt_tokens") is not None]
        peak = statistics.median(r["peak_prompt_tokens"] for r in ran) if ran else None
        handoffs = Counter(r.get("handoff") for r in ran)
        lines.append(
            f"| {arm} | {len(ran)} | {tokens(peak)} | {sum(r['edits'] for r in ran)} | "
            f"{tokens(sum(r.get('edit_rewrite_tokens') or 0 for r in ran))} | {sum(r['undos'] for r in ran)} | {sum(len(r['request_errors']) for r in ran)} | "
            + (" / ".join(str(handoffs[grade]) for grade in HANDOFFS) if any(map(handoffs.get, HANDOFFS)) else "-")
            + " |"
        )
    return lines


def versus(graded: list[dict], baseline: str) -> list[str]:
    """The Primary statistic and the Gate of the candidate against one baseline arm, over all tasks and then
    over each source's, with secondary numbers that are not part of the rule."""
    overall = compare(graded, baseline)
    result, gate = overall.primary, overall.gate
    lines = []
    if result:
        lines += [
            f"**Primary.** R = {result.r:.3f} over {len(result.ratios)} tasks "
            f"(geomean of median candidate / median {baseline} cost), two-sided sign-flip p = {result.p:.4f}"
            f"{' (exact)' if result.exact else ''}.",
            "",
        ]
        lines += ["| task | ratio |", "|---|---|"] + [f"| {t} | {v:.3f} |" for t, v in sorted(result.ratios.items())]
    else:
        lines.append("**Primary.** No task has graded runs in both arms.")
    lines += [
        "",
        f"**Gate.** Candidate solved {gate.candidate_solved}, {baseline} {gate.baseline_solved} "
        f"over {gate.pairs} (task, rep) pairs graded in both arms; "
        f"one-sided exact sign test p = {gate.p:.4f} that the candidate solves fewer: "
        f"{'PASS' if gate.passed else 'FAIL'}.",
    ]
    if unpaired := sorted(set(overall.tasks) - set(result.ratios if result else ())):
        lines += ["", "Tasks left out of R for lack of a graded run with a cost in both arms: " + ", ".join(unpaired)]

    in_arms = [r for r in graded if r["arm"] in (CANDIDATE, baseline)]
    source_of = lambda r: r.get("source") or "-"
    sources = sorted({source_of(r) for r in in_arms})
    by_source = [(source, compare([r for r in in_arms if source_of(r) == source], baseline)) for source in sources]
    if len(sources) > 1:
        lines += [
            "",
            "**By source.** The same rule over each source's tasks alone.",
            "",
            f"| source | tasks | R | p | candidate solved | {baseline} solved | gate p | gate |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for source, c in by_source:
            lines.append(
                f"| {source} | {len(c.primary.ratios) if c.primary else 0} | "
                f"{ratio(c.primary.r if c.primary else None)} | {f'{c.primary.p:.4f}' if c.primary else '-'} | "
                f"{c.gate.candidate_solved} | {c.gate.baseline_solved} | {c.gate.p:.4f} | "
                f"{'PASS' if c.gate.passed else 'FAIL'} |"
            )
    lines += [
        "",
        f"**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median "
        f"candidate / median {baseline}, as R is for cost. Cost per solved run is an arm's agent cost "
        f"over its solved runs.",
        "",
        f"| source | agent time ratio | turns ratio | candidate cost per solved | {baseline} cost per solved |",
        "|---|---|---|---|---|",
    ]
    for label, c in [("all", overall), *(by_source if len(sources) > 1 else [])]:
        lines.append(
            f"| {label} | {ratio(c.agent_sec_ratio)} | {ratio(c.turns_ratio)} | "
            f"{money(c.candidate_cost_per_solved)} | {money(c.baseline_cost_per_solved)} |"
        )
    return lines


def report_md(plan: dict, recs: list[dict]) -> str:
    graded = [r for r in recs if r["status"] in GRADED]
    excluded = [r for r in recs if r["status"] not in GRADED]
    lines = [
        f"# {plan['name']}",
        "",
        f"{plan['kind']} on {plan['model']}; judge {plan.get('judge_model')}; "
        + (f"AutomationBench tool schemas {plan['tool_schemas']}; " if "tool_schemas" in plan else "")
        + "arms: "
        + ", ".join(f"{arm} = {describe(info)}" for arm, info in plan["arms"].items()),
        "",
    ]
    # Records from before the session was read have no peak prompt, and their reports show none of its columns.
    peaks = any(r.get("peak_prompt_tokens") is not None for r in recs)
    if peaks:
        lines += arm_lines(list(plan["arms"]), recs) + [""]
    if plan["kind"] == "ab":
        baselines = [arm for arm in plan["arms"] if arm != CANDIDATE]
        for index, baseline in enumerate(baselines):
            if baselines != [BASELINE]:
                lines += ([""] if index else []) + [f"## Candidate against {baseline}", ""]
            lines += versus(graded, baseline)
    else:
        lines += [
            "| task | source | solved | agent min | "
            + ("peak prompt | " if peaks else "")
            + "agent cost | judge cost |",
            "|---|---|---|---|---|---|" + ("---|" if peaks else ""),
        ]
        for r in recs:
            agent_min = f"{r['agent_sec'] / 60:.1f}" if r.get("agent_sec") else "-"
            lines.append(
                f"| {r['task']} | {r['source']} | {r.get('solved', '-')} | {agent_min} | "
                + (f"{tokens(r.get('peak_prompt_tokens'))} | " if peaks else "")
                + f"{money(r.get('cost_usd'))} | {money(r.get('judge_cost_usd'))} |"
            )
    if excluded:
        lines += ["", "**Excluded** (no final outcome):"] + [
            f"- {r['task']} {r['arm']} rep {r['rep']}: {r['status']}, {r['error']}" for r in excluded
        ]
    return "\n".join(lines) + "\n"


def judge_lines(recs: list[dict]) -> list[str]:
    out = []
    for r in recs:
        if r.get("judge_cost_usd") is not None:
            flag = "  JUDGE COSTS MORE" if r["judge_cost_usd"] > (r.get("cost_usd") or 0) else ""
            out.append(
                f"  {r['task']:45} {r['arm']:9} agent {money(r.get('cost_usd'))}  "
                f"judge {money(r['judge_cost_usd'])}{flag}"
            )
    return out


@dataclass
class Tally:
    solved: int = 0
    graded: int = 0

    @property
    def solve_rate(self) -> float:
        return self.solved / self.graded


def freeze(
    recs: list[dict],
    published_pass_rates: dict[str, float | None],
    selections: dict[str, Selection],
    seed: int = FREEZE_SEED,
) -> tuple[list[dict], list[str]]:
    tally: dict[tuple[str, str], Tally] = defaultdict(Tally)
    peaks: dict[tuple[str, str], list[int]] = defaultdict(list)
    eligible: dict[str, set[str]] = defaultdict(set)
    for r in recs:
        if r["status"] not in GRADED or r["source"] not in selections:
            continue
        counts = tally[(r["source"], r["task"])]
        counts.solved += r["status"] == "solved"
        counts.graded += 1
        if r.get("peak_prompt_tokens") is not None:
            peaks[(r["source"], r["task"])].append(r["peak_prompt_tokens"])
        if selections[r["source"]].qualifies(r):
            eligible[r["source"]].add(r["task"])
    problems = [
        f"{source}: {len(eligible[source])} eligible, need {selection.least}"
        for source, selection in sorted(selections.items())
        if len(eligible[source]) < selection.least
    ]
    if problems:
        return [], problems
    chosen = []
    for source, selection in sorted(selections.items()):
        rng = random.Random(f"{seed}:{source}")
        names = sorted(eligible[source])
        draw = {name: rng.random() for name in names}

        def median_peak(name: str) -> float:
            return statistics.median(peaks[(source, name)])

        def rank(name: str) -> tuple:
            if selection.by_peak:
                return -median_peak(name), draw[name]
            pass_rate = published_pass_rates.get(name)
            return -tally[(source, name)].solve_rate, pass_rate is None, -(pass_rate or 0.0), draw[name]

        sizes = selection.sizes(len(names))
        picked = sorted(names, key=rank)[: sum(sizes.values())]
        shuffled = rng.sample(sorted(picked), len(picked))
        for split in sorted(sizes):
            count = sizes[split]
            chosen += [
                {
                    "task": name,
                    "source": source,
                    "prior": published_pass_rates.get(name),
                    "split": split,
                    "solve_rate": tally[(source, name)].solve_rate,
                }
                | ({"median_peak_prompt_tokens": median_peak(name)} if selection.by_peak else {})
                for name in shuffled[:count]
            ]
            shuffled = shuffled[count:]
    return chosen, []


def freeze_rule(source: str, selection: Selection) -> str:
    caps = []
    if selection.max_agent_sec is not None:
        caps.append(f"agent time <= {selection.max_agent_sec:g} s")
    if selection.max_cost_usd is not None:
        caps.append(f"cost <= ${selection.max_cost_usd:g}")
    splits = ", ".join(f"{count} {split}" for split, count in sorted(selection.splits.items()))
    quota = (
        f"{source}: {splits}"
        + (f" ({', '.join(caps)})" if caps else "")
        + "".join(f"; {split} down to {floor} if too few qualify" for split, floor in sorted(selection.floors.items()))
        + "".join(
            f"; below that, {split} alone takes every eligible task, at least {least}"
            for split, least in selection.fallback.items()
        )
    )
    if selection.by_peak:
        return (
            f"eligible: a graded calibration run within the caps whose peak prompt reached "
            f"{selection.min_peak_prompt_tokens:,} tokens; ranked by median peak prompt, highest first, then a "
            f"draw seeded per source; the quota taken from the top and split by a seeded sample. {quota}"
        )
    return (
        "eligible: a solved calibration run within the caps; ranked by calibration solve rate, then prior pass "
        "rate (unknown last), then a draw seeded per source; the quota taken from the top and split by a seeded "
        f"sample. {quota}"
    )


def merge_frozen(frozen: dict | None, freezes: dict[str, dict], tasks: list[dict]) -> dict:
    """frozen.json with these sources' freeze records and tasks replaced, every other source's left as it was. A
    frozen.json from before per-source records holds one record for all its tasks, and it stands for each of their
    sources."""
    frozen = frozen or {"sources": {}, "tasks": []}
    if "sources" not in frozen:
        record = {key: value for key, value in frozen.items() if key != "tasks"}
        frozen = {"sources": {task["source"]: record for task in frozen["tasks"]}, "tasks": frozen["tasks"]}
    return {
        "sources": dict(sorted((frozen["sources"] | freezes).items())),
        "tasks": [task for task in frozen["tasks"] if task["source"] not in freezes] + tasks,
    }
