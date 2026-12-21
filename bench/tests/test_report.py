import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

import pytest

from pi_bench.report import freeze, freeze_rule, merge_frozen, record, records, report_md
from pi_bench.runs import Attempt, RunKey, Status
from pi_bench.extension import REPO
from pi_bench.suite import Selection

SELECTIONS = {
    "a": Selection({"heldout": 3, "dev": 2}, max_agent_sec=600),
    "b": Selection({"long": 2}, max_cost_usd=3.0),
}


def rec(source, task, status="solved", agent_sec=300, cost_usd=1.0):
    return {"source": source, "task": task, "status": status, "agent_sec": agent_sec, "cost_usd": cost_usd}


def calibration(n=8):
    return [rec(source, f"{source}-{i}") for source in SELECTIONS for i in range(n)]


def picked(chosen, source):
    return {t["task"] for t in chosen if t["source"] == source}


def test_freeze_fills_each_source_quota_split_by_split():
    chosen, problems = freeze(calibration(), {}, SELECTIONS)
    assert problems == []
    counts = {}
    for t in chosen:
        counts[(t["source"], t["split"])] = counts.get((t["source"], t["split"]), 0) + 1
    assert counts == {("a", "heldout"): 3, ("a", "dev"): 2, ("b", "long"): 2}


def test_freezing_one_source_picks_what_freezing_every_source_picks_for_it():
    recs = calibration() + [rec("a", "a-slow", agent_sec=900), rec("b", "b-x", status="unsolved")]
    alone, problems = freeze(recs, {}, {"a": SELECTIONS["a"]})
    assert problems == []
    assert alone == [t for t in freeze(recs, {}, SELECTIONS)[0] if t["source"] == "a"]


def test_freeze_is_seeded():
    assert freeze(calibration(), {}, SELECTIONS) == freeze(calibration(), {}, SELECTIONS)
    assert freeze(calibration(), {}, SELECTIONS, seed=1) != freeze(calibration(), {}, SELECTIONS, seed=2)


def test_freeze_ranks_by_solve_rate_then_prior_with_unknown_last():
    recs = [
        rec("b", "b-sure"),
        rec("b", "b-sure"),
        rec("b", "b-prior-0"),
        rec("b", "b-prior-0", status="unsolved"),
        rec("b", "b-no-prior"),
        rec("b", "b-no-prior", status="unsolved"),
        rec("b", "b-third"),
        rec("b", "b-third", status="unsolved"),
        rec("b", "b-third", status="unsolved"),
    ]
    priors = {"b-sure": 0.1, "b-prior-0": 0.0, "b-third": 0.99}
    chosen, problems = freeze(recs + calibration(), priors, {"b": Selection({"long": 2})})
    assert problems == []
    assert "b-sure" in picked(chosen, "b")
    chosen, _ = freeze(recs, priors, {"b": Selection({"long": 2})})
    assert picked(chosen, "b") == {"b-sure", "b-prior-0"}
    chosen, _ = freeze(recs, priors, {"b": Selection({"long": 3})})
    assert picked(chosen, "b") == {"b-sure", "b-prior-0", "b-no-prior"}


def test_freeze_breaks_full_ties_with_the_seeded_draw():
    recs = [rec("b", f"b-{i}") for i in range(6)]
    picks = {
        frozenset(picked(freeze(recs, {}, {"b": Selection({"long": 2})}, seed=seed)[0], "b")) for seed in range(20)
    }
    assert len(picks) > 1


def test_a_task_is_eligible_only_with_a_solved_run_within_its_source_caps():
    recs = [
        rec("a", "a-slow", agent_sec=601),
        rec("a", "a-untimed", agent_sec=None),
        rec("a", "a-unsolved", status="unsolved"),
        rec("a", "a-errored", status="errored"),
        rec("a", "a-at-cap", agent_sec=600),
        rec("a", "a-once", agent_sec=900),
        rec("a", "a-once", agent_sec=100),
        rec("b", "b-dear", cost_usd=3.01),
        rec("b", "b-uncosted", cost_usd=None),
        rec("b", "b-at-cap", cost_usd=3.0),
    ]
    selections = {"a": Selection({"dev": 2}, max_agent_sec=600), "b": Selection({"long": 1}, max_cost_usd=3.0)}
    chosen, problems = freeze(recs, {}, selections)
    assert problems == []
    assert picked(chosen, "a") == {"a-at-cap", "a-once"}
    assert picked(chosen, "b") == {"b-at-cap"}


def test_the_solve_rate_counts_every_graded_run_and_no_errored_one():
    recs = [
        rec("b", "b-1"),
        rec("b", "b-1", status="errored"),
        rec("b", "b-1", status="incomplete"),
        rec("b", "b-2"),
        rec("b", "b-2", status="unsolved"),
    ]
    chosen, _ = freeze(recs, {}, {"b": Selection({"long": 2})})
    assert {t["task"]: t["solve_rate"] for t in chosen} == {"b-1": 1.0, "b-2": 0.5}


def test_freeze_names_every_source_short_of_its_total_even_one_the_calibration_left_out():
    recs = [rec("a", f"a-{i}") for i in range(4)]
    chosen, problems = freeze(recs, {}, SELECTIONS)
    assert chosen == []
    assert problems == ["a: 4 eligible, need 5", "b: 0 eligible, need 2"]


def test_freeze_counts_a_task_solved_in_several_reps_once():
    chosen, _ = freeze(calibration(5) + [rec("a", "a-0")], {}, SELECTIONS)
    names = [t["task"] for t in chosen]
    assert len(names) == len(set(names)) == 7


def peak_rec(task, peak, status="unsolved", cost_usd=1.0, source="b"):
    return rec(source, task, status=status, cost_usd=cost_usd) | {"peak_prompt_tokens": peak}


BY_PEAK = {"b": Selection({"long": 2, "long-dev": 1}, max_cost_usd=8.0, min_peak_prompt_tokens=100_000)}


def test_a_peak_freeze_takes_the_largest_median_peak_prompts_solved_or_not():
    recs = [
        peak_rec("b-huge", 300_000),
        peak_rec("b-huge", 100_000),
        peak_rec("b-huge", 400_000),
        peak_rec("b-big", 180_000, status="solved"),
        peak_rec("b-mid", 150_000),
        peak_rec("b-small", 120_000),
        peak_rec("b-tiny", 99_999),
        peak_rec("b-dear", 900_000, cost_usd=8.5),
    ]
    chosen, problems = freeze(recs, {}, BY_PEAK)
    assert problems == []
    assert {t["task"]: t["median_peak_prompt_tokens"] for t in chosen} == {
        "b-huge": 300_000,
        "b-big": 180_000,
        "b-mid": 150_000,
    }
    assert sorted(t["split"] for t in chosen) == ["long", "long", "long-dev"]


def test_a_task_with_one_large_run_is_eligible_and_ranked_by_the_median_of_all_its_runs():
    recs = [
        peak_rec("b-once", 500_000),
        peak_rec("b-once", 10_000),
        peak_rec("b-once", 20_000),
        peak_rec("b-steady", 110_000),
        peak_rec("b-third", 105_000),
        peak_rec("b-fourth", 101_000),
    ]
    chosen, _ = freeze(recs, {}, BY_PEAK)
    assert {t["task"] for t in chosen} == {"b-steady", "b-third", "b-fourth"}
    chosen, _ = freeze(recs[:4], {}, {"b": Selection({"long": 2}, max_cost_usd=8.0, min_peak_prompt_tokens=100_000)})
    assert {t["task"]: t["median_peak_prompt_tokens"] for t in chosen} == {"b-steady": 110_000, "b-once": 20_000}


def test_a_peak_freeze_names_a_source_short_of_eligible_tasks():
    assert freeze([peak_rec("b-1", 200_000), peak_rec("b-2", 50_000)], {}, BY_PEAK) == ([], ["b: 1 eligible, need 3"])


SHRINKS = {
    "b": Selection({"long": 4, "long-dev": 1}, max_cost_usd=8.0, min_peak_prompt_tokens=100_000, floors={"long": 2})
}


@pytest.mark.parametrize(
    "eligible, splits",
    [(6, {"long": 4, "long-dev": 1}), (4, {"long": 3, "long-dev": 1}), (3, {"long": 2, "long-dev": 1})],
)
def test_a_short_freeze_shrinks_only_a_split_with_a_floor(eligible, splits):
    recs = [peak_rec(f"b-{i}", 200_000 + i) for i in range(eligible)]
    chosen, problems = freeze(recs, {}, SHRINKS)
    assert problems == []
    assert {split: sum(t["split"] == split for t in chosen) for split in splits} == splits
    assert len(chosen) == sum(splits.values())


def test_a_freeze_below_the_floors_names_what_it_needs():
    recs = [peak_rec(f"b-{i}", 200_000) for i in range(2)]
    assert freeze(recs, {}, SHRINKS) == ([], ["b: 2 eligible, need 3"])


FALLS_BACK = {
    "b": Selection(
        {"long": 4, "long-dev": 2},
        max_cost_usd=8.0,
        min_peak_prompt_tokens=100_000,
        floors={"long": 3},
        fallback={"long": 2},
    )
}


@pytest.mark.parametrize("eligible, splits", [(5, {"long": 3, "long-dev": 2}), (4, {"long": 4}), (2, {"long": 2})])
def test_below_the_floors_every_eligible_task_goes_to_the_fallback_split(eligible, splits):
    chosen, problems = freeze([peak_rec(f"b-{i}", 200_000 + i) for i in range(eligible)], {}, FALLS_BACK)
    assert problems == []
    assert {split: sum(t["split"] == split for t in chosen) for split in ("long", "long-dev")} == {
        "long": 0,
        "long-dev": 0,
    } | splits


def test_a_freeze_below_the_fallback_names_what_it_needs():
    assert freeze([peak_rec("b-0", 200_000)], {}, FALLS_BACK) == ([], ["b: 1 eligible, need 2"])


def test_a_freeze_rule_states_its_fallback():
    assert freeze_rule("b", FALLS_BACK["b"]).endswith(
        "; long down to 3 if too few qualify; below that, long alone takes every eligible task, at least 2"
    )


def test_a_freeze_rule_states_how_far_a_split_may_shrink():
    assert freeze_rule("b", SHRINKS["b"]).endswith(
        "b: 4 long, 1 long-dev (cost <= $8); long down to 2 if too few qualify"
    )


def test_each_source_states_its_own_freeze_rule():
    assert freeze_rule("b", BY_PEAK["b"]) == (
        "eligible: a graded calibration run within the caps whose peak prompt reached 100,000 tokens; ranked by "
        "median peak prompt, highest first, then a draw seeded per source; the quota taken from the top and split by "
        "a seeded sample. b: 2 long, 1 long-dev (cost <= $8)"
    )
    assert freeze_rule("a", SELECTIONS["a"]).endswith("a: 2 dev, 3 heldout (agent time <= 600 s)")
    assert freeze_rule("a", SELECTIONS["a"]).startswith("eligible: a solved calibration run within the caps;")


def test_a_freeze_replaces_its_own_sources_and_keeps_every_other_one():
    frozen = {
        "sources": {"swe-rebench": {"rule": "old swe"}, "b": {"rule": "old b"}},
        "tasks": [
            {"source": "swe-rebench", "task": "s1"},
            {"source": "b", "task": "old"},
            {"source": "shellbench", "task": "h1"},
        ],
    }
    merged = merge_frozen(
        frozen,
        {"b": {"rule": "new b"}, "a": {"rule": "new a"}},
        [{"source": "b", "task": "new"}, {"source": "a", "task": "a1"}],
    )
    assert merged == {
        "sources": {"a": {"rule": "new a"}, "b": {"rule": "new b"}, "swe-rebench": {"rule": "old swe"}},
        "tasks": [
            {"source": "swe-rebench", "task": "s1"},
            {"source": "shellbench", "task": "h1"},
            {"source": "b", "task": "new"},
            {"source": "a", "task": "a1"},
        ],
    }
    assert merge_frozen(None, {"b": {"rule": "b"}}, []) == {"sources": {"b": {"rule": "b"}}, "tasks": []}


def test_a_frozen_json_from_before_per_source_records_keeps_its_record_for_each_source_a_freeze_leaves():
    flat = {
        "created": "c",
        "rule": "old",
        "seed": 1,
        "tasks": [{"source": "swe-rebench", "task": "s1"}, {"source": "b", "task": "old"}],
    }
    assert merge_frozen(flat, {"b": {"rule": "new b"}}, [{"source": "b", "task": "new"}]) == {
        "sources": {"b": {"rule": "new b"}, "swe-rebench": {"created": "c", "rule": "old", "seed": 1}},
        "tasks": [{"source": "swe-rebench", "task": "s1"}, {"source": "b", "task": "new"}],
    }


PLAN = {
    "name": "x",
    "kind": "ab",
    "model": "m",
    "judge_model": "j",
    "arms": {
        "baseline": {"extension": "pi-shellmode", "ref": "abc", "commit": "0" * 40},
        "candidate": {"extension": "pi-shellmode", "ref": "worktree", "commit": "1" * 40},
    },
}


def run(task, arm, rep, solved=True, cost=1.0, status=None, **fields):
    status = status or ("solved" if solved else "unsolved")
    return {
        "task": task,
        "arm": arm,
        "rep": rep,
        "status": status,
        "solved": solved,
        "cost_usd": cost,
        "error": "boom" if status == "errored" else None,
        **fields,
    }


def gate_line(candidate, baseline, pairs, p, verdict):
    return (
        f"Candidate solved {candidate}, baseline {baseline} over {pairs} (task, rep) pairs graded in both arms; "
        f"one-sided exact sign test p = {p} that the candidate solves fewer: {verdict}."
    )


def test_the_gate_counts_only_reps_graded_in_both_arms():
    recs = [run("t1", arm, 1) for arm in ("candidate", "baseline")]
    recs += [run("t2", "candidate", 1), run("t2", "baseline", 1, status="errored")]
    text = report_md(PLAN, recs)
    assert "over 1 tasks" in text
    assert gate_line(1, 1, 1, "1.0000", "PASS") in text


def test_an_error_in_one_arm_drops_that_rep_from_both_sides_of_the_gate():
    recs = [run("t", "baseline", rep) for rep in (1, 2, 3)]
    recs += [
        run("t", "candidate", 1),
        run("t", "candidate", 2, status="errored"),
        run("t", "candidate", 3, status="errored"),
    ]
    assert gate_line(1, 1, 1, "1.0000", "PASS") in report_md(PLAN, recs)


def test_a_timeout_that_recorded_no_cost_still_counts_as_unsolved_in_the_gate():
    recs = [run(task, "baseline", 1) for task in ("t1", "t2", "t3")]
    recs += [
        run("t1", "candidate", 1),
        run("t2", "candidate", 1, solved=False, cost=None),
        run("t3", "candidate", 1, solved=False, cost=0.0),
    ]
    text = report_md(PLAN, recs)
    assert gate_line(1, 3, 3, "0.2500", "PASS") in text
    assert "left out of R for lack of a graded run with a cost in both arms: t2, t3" in text


def test_the_gate_fails_when_five_reps_lose_a_solve():
    recs = []
    for task in ("t1", "t2", "t3", "t4", "t5"):
        for rep in (1, 2):
            recs += [run(task, "baseline", rep), run(task, "candidate", rep, solved=rep == 1)]
    assert gate_line(5, 10, 10, "0.0312", "FAIL") in report_md(PLAN, recs)


def test_the_gate_fails_when_two_tasks_go_from_three_of_three_to_none():
    recs = []
    for task in ("t1", "t2", "t3"):
        for rep in (1, 2, 3):
            recs += [run(task, "baseline", rep), run(task, "candidate", rep, solved=task == "t3")]
    assert gate_line(3, 9, 9, "0.0156", "FAIL") in report_md(PLAN, recs)


def test_a_win_and_a_loss_in_one_task_both_count_in_the_gate():
    recs = [
        run("t", "baseline", 1),
        run("t", "candidate", 1, solved=False),
        run("t", "baseline", 2, solved=False),
        run("t", "candidate", 2),
    ]
    assert gate_line(1, 1, 2, "0.7500", "PASS") in report_md(PLAN, recs)


def test_ab_report_states_the_primary_statistic_and_the_gate():
    recs = []
    for task, (cand, base) in {"t1": (1.0, 2.0), "t2": (2.0, 1.0), "t3": (1.0, 4.0)}.items():
        recs += [run(task, "candidate", 1, cost=cand), run(task, "baseline", 1, cost=base)]
    recs.append({"task": "t4", "arm": "candidate", "rep": 1, "status": "errored", "error": "boom"})
    text = report_md(PLAN, recs)
    assert f"R = {2 ** (-2 / 3):.3f} over 3 tasks" in text
    assert "p = 0.7500 (exact)" in text
    assert gate_line(3, 3, 3, "1.0000", "PASS") in text
    assert "t4 candidate rep 1: errored, boom" in text


def test_with_two_baselines_the_report_compares_the_candidate_with_each_under_its_own_heading():
    plan = {
        "name": "x",
        "kind": "ab",
        "model": "m",
        "judge_model": "j",
        "arms": {
            "codemode": {"pi": "codemode", "settings": {"defaultTools": ["+codemode"]}},
            "default": {"pi": "default", "settings": {}},
            "candidate": {"extension": "pi-shellmode", "ref": "main", "commit": "1" * 40},
        },
    }
    recs = []
    for task, (cand, codemode, default) in {"t1": (1.0, 2.0, 4.0), "t2": (2.0, 1.0, 4.0)}.items():
        recs += [
            run(task, "candidate", 1, cost=cand, source=task, agent_sec=100, turns=10),
            run(task, "default", 1, cost=default, source=task, agent_sec=400, turns=40),
            run(task, "codemode", 1, solved=False, cost=codemode, source=task, agent_sec=200, turns=5),
        ]
    text = report_md(plan, recs)
    assert "arms: codemode = pi:codemode, default = pi:default, candidate = main (111111111111)\n" in text
    codemode, default = text.split("\n## Candidate against codemode\n")[1].split("\n## Candidate against default\n")
    assert "R = 1.000 over 2 tasks (geomean of median candidate / median codemode cost)" in codemode
    assert "Candidate solved 2, codemode 0 over 2 (task, rep) pairs graded in both arms" in codemode
    assert (
        f"R = {(1 / 4 * 2 / 4) ** 0.5:.3f} over 2 tasks (geomean of median candidate / median default cost)" in default
    )
    assert "Candidate solved 2, default 2 over 2 (task, rep) pairs graded in both arms" in default
    assert "| t1 | 1 | 0.500 | 1.0000 | 1 | 0 | 1.0000 | PASS |" in codemode
    assert "| t1 | 1 | 0.250 | 1.0000 | 1 | 1 | 1.0000 | PASS |" in default
    assert "| source | tasks | R | p | candidate solved | codemode solved | gate p | gate |" in codemode
    assert (
        "| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |" in default
    )
    assert "| all | 0.500 | 2.000 | $1.5000 | - |\n| t1 | 0.500 | 2.000 | $1.0000 | - |" in codemode
    assert "| all | 0.250 | 0.250 | $1.5000 | $4.0000 |\n| t1 | 0.250 | 0.250 | $1.0000 | $4.0000 |" in default


def error_of(reason: str) -> str:
    key = RunKey("shellbench:t1", "candidate", 1, "m")
    return record(
        {"key": asdict(key), "name": "t1", "source": "shellbench"}, Attempt(key, 1, Status.ERRORED, reason), 1, REPO
    )["error"]


def test_a_run_error_names_no_host_path():
    home, repo = Path.home(), str(REPO)
    reason = (
        f"FileNotFoundError: [Errno 2] No such file or directory: {os.path.join(repo, 'bench', 'runs')!r}; "
        f"{home.as_posix()}/.pi/token, {repo[0].swapcase()}{repo[1:]}\\bench"
    )
    assert error_of(reason) == (
        f"FileNotFoundError: [Errno 2] No such file or directory: "
        f"{os.path.join('.', 'bench', 'runs')!r}; ~/.pi/token, .\\bench"
    )
    assert error_of(f"cwd is {home}.") == "cwd is ~."


@pytest.mark.skipif(os.name != "nt", reason="Windows may spell the temp dir in 8.3 form, which home misses")
def test_a_run_error_names_no_temp_dir_however_windows_spells_it():
    reason = f"OSError: cannot open {os.path.join(tempfile.gettempdir(), 'harbor', 'job.log')}"
    assert error_of(reason) == f"OSError: cannot open {os.path.join('<tmp>', 'harbor', 'job.log')}"


def test_a_temp_path_inside_a_task_container_stays_as_it_is():
    assert error_of("tar: /tmp/3f2a9c.tar: Cannot open") == "tar: /tmp/3f2a9c.tar: Cannot open"


def opposite_sources():
    """Source a: the candidate costs half and solves the same. Source b: it costs double and solves none."""
    recs = []
    for i in range(4):
        recs += [
            run(f"a{i}", "candidate", 1, cost=1.0, source="a", agent_sec=100, turns=10),
            run(f"a{i}", "baseline", 1, cost=2.0, source="a", agent_sec=200, turns=40),
        ]
    for i in range(5):
        recs += [
            run(f"b{i}", "candidate", 1, solved=False, cost=2.0, source="b", agent_sec=300, turns=20),
            run(f"b{i}", "baseline", 1, cost=1.0, source="b", agent_sec=100, turns=10),
        ]
    return recs


def test_each_source_gets_its_own_r_p_and_gate():
    text = report_md(PLAN, opposite_sources())
    assert f"R = {2 ** (1 / 9):.3f} over 9 tasks" in text
    assert gate_line(4, 9, 9, "0.0312", "FAIL") in text
    assert (
        "| source | tasks | R | p | candidate solved | baseline solved | gate p | gate |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| a | 4 | 0.500 | 0.1250 | 4 | 4 | 1.0000 | PASS |\n"
        "| b | 5 | 2.000 | 0.0625 | 0 | 5 | 0.0312 | FAIL |\n"
    ) in text


def test_secondary_numbers_come_overall_and_per_source():
    text = report_md(PLAN, opposite_sources())
    assert "**Secondary, not part of the rule.**" in text
    time, turns = (0.5**4 * 3**5) ** (1 / 9), (0.25**4 * 2**5) ** (1 / 9)
    assert (
        f"| all | {time:.3f} | {turns:.3f} | $3.5000 | $1.4444 |\n"
        "| a | 0.500 | 0.250 | $1.0000 | $2.0000 |\n"
        "| b | 3.000 | 2.000 | - | $1.0000 |\n"
    ) in text


def test_time_and_turns_compare_task_by_task_so_a_missing_run_of_a_short_task_moves_nothing():
    recs = [
        run(task, arm, rep, agent_sec=sec, turns=sec / 10)
        for task, sec in (("short", 10), ("long", 1000))
        for arm in ("candidate", "baseline")
        for rep in (1, 2)
    ]
    recs.remove(run("short", "candidate", 2, agent_sec=10, turns=1.0))
    assert report_md(PLAN, recs).endswith("| all | 1.000 | 1.000 | $1.0000 | $1.0000 |\n")


def test_time_and_turns_take_each_task_median_so_one_slow_rep_moves_nothing():
    recs = [
        run("t1", arm, rep, agent_sec=sec, turns=sec / 10)
        for arm, secs in (("candidate", (10, 10, 1000)), ("baseline", (10, 10, 10)))
        for rep, sec in enumerate(secs)
    ]
    assert report_md(PLAN, recs).endswith("| all | 1.000 | 1.000 | $1.0000 | $1.0000 |\n")


def test_a_time_that_is_not_positive_counts_as_not_recorded():
    recs = [run("t1", "candidate", 1, agent_sec=-1.0, turns=0), run("t1", "baseline", 1, agent_sec=5.0, turns=3)]
    assert report_md(PLAN, recs).endswith("| all | - | - | $1.0000 | $1.0000 |\n")


@pytest.mark.parametrize("missing", [None, 0.0])
def test_a_solved_run_without_a_cost_does_not_cheapen_cost_per_solved(missing):
    recs = [
        run("t1", "candidate", 1, cost=1.0),
        run("t1", "candidate", 2, cost=missing),
        run("t1", "baseline", 1, cost=1.0),
        run("t1", "baseline", 2, cost=1.0),
    ]
    assert report_md(PLAN, recs).endswith("| all | - | - | $1.0000 | $1.0000 |\n")


def test_a_source_named_all_keeps_its_own_row_beside_the_all_task_row():
    recs = [
        run(task, arm, 1, cost=cost, source=source)
        for task, source in (("t1", "all"), ("t2", "b"))
        for arm, cost in (("candidate", 1.0), ("baseline", 2.0))
    ]
    row = "| - | - | $1.0000 | $2.0000 |\n"
    assert report_md(PLAN, recs).endswith(f"| all {row}| all {row}| b {row}")


def test_runs_without_a_source_share_a_row_named_with_a_dash():
    recs = [
        run("t1", "candidate", 1, source="a"),
        run("t1", "baseline", 1, source="a"),
        run("t2", "candidate", 1),
        run("t2", "baseline", 1),
    ]
    text = report_md(PLAN, recs)
    assert "| - | 1 | 1.000 | 1.0000 | 1 | 1 | 1.0000 | PASS |\n| a | 1 | 1.000 |" in text
    assert "None" not in text


def test_a_single_source_run_prints_no_source_table():
    recs = [r for r in opposite_sources() if r["source"] == "a"]
    text = report_md(PLAN, recs)
    assert "**By source.**" not in text
    assert text.endswith("| all | 0.500 | 0.250 | $1.0000 | $2.0000 |\n")


def test_a_task_in_one_arm_only_drops_out_of_its_source_r():
    recs = opposite_sources() + [run("b-lone", "candidate", 1, source="b"), run("c-lone", "candidate", 1, source="c")]
    text = report_md(PLAN, recs)
    assert "| b | 5 | 2.000 | 0.0625 | 0 | 5 | 0.0312 | FAIL |" in text
    assert "| c | 0 | - | - | 0 | 0 | 1.0000 | PASS |" in text
    assert "left out of R for lack of a graded run with a cost in both arms: b-lone, c-lone" in text


def test_old_records_without_the_secondary_fields_print_a_dash():
    recs = [run("t1", "candidate", 1, cost=1.0), run("t1", "baseline", 1, cost=3.0)]
    assert report_md(PLAN, recs).endswith("| all | - | - | $1.0000 | $3.0000 |\n")
    no_costs = [{k: v for k, v in r.items() if k != "cost_usd"} for r in recs]
    assert report_md(PLAN, no_costs).endswith("| all | - | - | - | - |\n")


def test_the_report_header_names_the_plans_tool_schemas():
    text = report_md(PLAN | {"tool_schemas": "plain"}, [])
    assert text.splitlines()[2].startswith("ab on m; judge j; AutomationBench tool schemas plain; arms: baseline = ")


def test_a_record_names_the_plans_tool_schemas_only_for_a_source_built_both_ways(tmp_path):
    planned = [
        {
            "key": {"task": f"{source}:t", "arm": "candidate", "rep": 1, "model": "m"},
            "source": source,
            "name": "t",
            "split": "heldout",
        }
        for source in ("automationbench", "shellbench")
    ]
    for name, plan in (("plain", {"runs": planned, "tool_schemas": "plain"}), ("old", {"runs": planned})):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    assert [rec.get("tool_schemas") for rec in records(tmp_path / "plain")] == ["plain", None]
    assert all("tool_schemas" not in rec for rec in records(tmp_path / "old"))


def trial(tmp_path, session_entries, metadata):
    directory = tmp_path / "jobs" / "job" / "t1__abc"
    (directory / "agent" / "pi" / "sessions").mkdir(parents=True)
    (directory / "agent" / "pi" / "sessions" / "s.jsonl").write_text(
        "".join(json.dumps(entry) + "\n" for entry in session_entries), encoding="utf-8"
    )
    (directory / "result.json").write_text(
        json.dumps(
            {
                "agent_result": {
                    "n_input_tokens": 1_000,
                    "n_cache_tokens": 600,
                    "n_output_tokens": 50,
                    "cost_usd": 0.5,
                    "metadata": {"turns": 2, "cache_write_tokens": 300, **metadata},
                }
            }
        ),
        encoding="utf-8",
    )
    return directory


def test_a_record_carries_the_session_s_peak_prompt_edits_undos_errors_and_handoff(tmp_path):
    home = Path.home().as_posix()
    entries = [
        {
            "type": "message",
            "id": "a1",
            "message": {
                "role": "assistant",
                "stopReason": "toolUse",
                "usage": {"input": 5, "cacheRead": 1_000, "cacheWrite": 200},
            },
        },
        {"type": "message", "id": "r1", "message": {"role": "toolResult"}},
        {"type": "context_edit", "id": "e1", "targetId": "r0", "replacement": None},
        {
            "type": "message",
            "id": "a2",
            "message": {"role": "assistant", "stopReason": "error", "errorMessage": f"400 bad request at {home}/x"},
        },
        {"type": "context_edit", "id": "e2", "targetId": "r0", "replacement": {"content": "back"}},
    ]
    directory = trial(tmp_path, entries, {"handoff": "malformed"})
    key = RunKey("shellbench:t1", "candidate", 1, "m")
    out = record(
        {"key": asdict(key), "name": "t1", "source": "shellbench", "split": "heldout"},
        Attempt(key, 1, Status.ERRORED, "PiRunError", str(directory)),
        1,
        tmp_path,
    )
    assert {field: out[field] for field in ("peak_prompt_tokens", "edits", "undos", "request_errors", "handoff")} == {
        "peak_prompt_tokens": 1_205,
        "edits": 1,
        "undos": 1,
        "handoff": "malformed",
        "request_errors": [{"status": 400, "message": "400 bad request at ~/x", "edits_before": 1}],
    }
    assert out["trial_dir"] == "jobs/job/t1__abc"


def test_a_record_counts_each_step_s_requests_once_and_the_continued_session_once(tmp_path):
    directory = tmp_path / "jobs" / "job" / "t1__abc"
    first = [
        {
            "type": "message",
            "id": "a1",
            "message": {
                "role": "assistant",
                "stopReason": "toolUse",
                "usage": {"input": 5, "cacheRead": 0, "cacheWrite": 900},
            },
        },
        {"type": "message", "id": "r1", "message": {"role": "toolResult"}},
        {
            "type": "message",
            "id": "a2",
            "message": {
                "role": "assistant",
                "stopReason": "stop",
                "usage": {"input": 5, "cacheRead": 900, "cacheWrite": 100},
            },
        },
    ]
    second = [
        {"type": "message", "id": "u2", "message": {"role": "user"}},
        {
            "type": "message",
            "id": "a3",
            "message": {
                "role": "assistant",
                "stopReason": "toolUse",
                "usage": {"input": 5, "cacheRead": 1_000, "cacheWrite": 50},
            },
        },
        {"type": "message", "id": "r3", "message": {"role": "toolResult"}},
        {"type": "context_edit", "id": "e1", "targetId": "r1", "replacement": {"content": "[result removed]"}},
        {
            "type": "message",
            "id": "a4",
            "message": {
                "role": "assistant",
                "stopReason": "stop",
                "usage": {"input": 5, "cacheRead": 700, "cacheWrite": 20},
            },
        },
    ]
    # Each step keeps a copy of the session so far, and accounts for its own requests only.
    for name, entries in (("one", first), ("two", first + second)):
        (directory / "steps" / name / "agent" / "pi" / "sessions").mkdir(parents=True)
        (directory / "steps" / name / "agent" / "pi" / "sessions" / "s.jsonl").write_text(
            "".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8"
        )
    minute = {"started_at": "2026-12-09T10:00:00Z", "finished_at": "2026-12-09T10:01:00Z"}
    (directory / "result.json").write_text(
        json.dumps(
            {
                "step_results": [
                    {
                        "step_name": name,
                        "agent_execution": minute,
                        "agent_result": {
                            "n_input_tokens": fresh + read + write,
                            "n_cache_tokens": read,
                            "n_output_tokens": 40,
                            "cost_usd": cost,
                            "metadata": {"turns": 2, "cache_write_tokens": write, "settings": {"pi": "1.10.0"}},
                        },
                    }
                    for name, fresh, read, write, cost in (("one", 10, 900, 1_000, 0.25), ("two", 10, 1_700, 70, 0.5))
                ]
            }
        ),
        encoding="utf-8",
    )
    key = RunKey("errands:t1", "candidate", 1, "m")
    out = record(
        {"key": asdict(key), "name": "t1", "source": "errands", "split": "errands"},
        Attempt(key, 1, Status.SOLVED, "reward 1.0", str(directory)),
        1,
        tmp_path,
    )
    assert {
        field: out[field]
        for field in (
            "cost_usd",
            "cache_read_tokens",
            "cache_write_tokens",
            "input_tokens",
            "output_tokens",
            "turns",
            "agent_sec",
            "peak_prompt_tokens",
            "edits",
            "undos",
            "settings",
        )
    } == {
        "cost_usd": 0.75,
        "cache_read_tokens": 2_600,
        "cache_write_tokens": 1_070,
        "input_tokens": 20,
        "output_tokens": 80,
        "turns": 4,
        "agent_sec": 120.0,
        "peak_prompt_tokens": 1_055,
        "edits": 1,
        "undos": 0,
        "settings": {"pi": "1.10.0"},
    }


def arm_rec(arm, peak, edits=0, undos=0, errors=0, handoff=None, rewrite=0):
    return run("t", arm, 1) | {
        "peak_prompt_tokens": peak,
        "edits": edits,
        "edit_rewrite_tokens": rewrite,
        "undos": undos,
        "request_errors": [{"status": 500}] * errors,
        "handoff": handoff,
    }


def test_the_report_shows_each_arm_s_median_peak_prompt_its_totals_and_its_handoff_grades():
    recs = [
        arm_rec("baseline", 100_000, handoff="ok"),
        arm_rec("baseline", 300_000, errors=1, handoff="missing"),
        arm_rec("candidate", 90_000, edits=3, handoff="ok", rewrite=12_000),
        arm_rec("candidate", 110_000, edits=1, undos=1, errors=2, handoff="ok", rewrite=500),
        arm_rec("candidate", 200_000, handoff="malformed"),
        run("t", "candidate", 2, status="errored"),
    ]
    text = report_md(PLAN, recs)
    assert (
        "| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors "
        "| handoff ok / missing / malformed |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| baseline | 2 | 200,000 | 0 | 0 | 0 | 1 | 1 / 1 / 0 |\n"
        "| candidate | 3 | 110,000 | 4 | 12,500 | 1 | 2 | 2 / 0 / 1 |\n"
    ) in text


def test_an_arm_with_no_handoff_note_asked_shows_a_dash_for_the_handoff():
    text = report_md(PLAN, [arm_rec("baseline", 1_000), arm_rec("candidate", 2_000)])
    assert "| baseline | 1 | 1,000 | 0 | 0 | 0 | 0 | - |\n" in text


def test_a_report_of_records_without_a_peak_prompt_shows_none_of_the_session_columns():
    calibration = PLAN | {"kind": "calibrate", "arms": {"baseline": PLAN["arms"]["baseline"]}}
    calibrated = run("t", "baseline", 1) | {"source": "a"}
    assert "peak" not in report_md(PLAN, [run("t", "candidate", 1)]) + report_md(calibration, [calibrated])
    with_peak = report_md(
        calibration, [calibrated | {"peak_prompt_tokens": 1_000, "edits": 0, "undos": 0, "request_errors": []}]
    )
    assert "| task | source | solved | agent min | peak prompt | agent cost | judge cost |" in with_peak
