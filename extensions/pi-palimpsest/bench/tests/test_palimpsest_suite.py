import functools
import json
from types import SimpleNamespace

from harbor.models.job.config import JobConfig
from harbor.trial.trial import Trial

from pi_bench import extension
from pi_bench import harbor_io
from pi_bench import supervisor
from pi_bench.suite import (
    SPLITS,
    Task,
    candidates,
    handoffs,
    pinned_split,
    resumes,
    selections,
    sources,
    swe_rebench_order,
)

PALIMPSEST = extension.load("pi-palimpsest")
CONFIG = PALIMPSEST.suite
SOURCES = sources(CONFIG)


def test_swe_rebench_candidates_follow_the_seeded_rule():
    config = CONFIG
    excluded = config["sources"]["swe-rebench"]["exclude"]
    expected = [name for name in swe_rebench_order(config) if name not in excluded][:24]
    assert [task.name for task in candidates("swe-rebench", config)] == expected


def test_each_source_lists_its_candidates_with_no_excluded_task():
    config = CONFIG
    expected = {
        "swe-rebench": 24,
        "shellbench": 20 - len(config["sources"]["shellbench"]["exclude"]),
        "automationbench": 24,
        "terminal-bench-science": 70 - len(config["sources"]["terminal-bench-science"]["exclude"]),
    }
    for source, count in expected.items():
        names = [task.name for task in candidates(source, config)]
        assert len(names) == len(set(names)) == count
        assert not set(names) & set(config["sources"][source].get("exclude", []))
        assert all(name and not name.startswith("#") and " " not in name for name in names)


def test_every_source_but_a_pinned_one_has_a_freeze_quota_its_candidates_can_fill():
    config = CONFIG
    quotas = selections(config)
    assert set(quotas) == set(SOURCES) - {"errands"}
    assert {
        source: (q.splits, q.max_agent_sec, q.max_cost_usd, q.min_peak_prompt_tokens, q.floors, q.fallback)
        for source, q in quotas.items()
    } == {
        "swe-rebench": ({"heldout": 8, "dev": 4}, 900, None, None, {}, {}),
        "automationbench": ({"heldout": 8, "dev": 6}, 600, None, None, {}, {}),
        "shellbench": ({"heldout": 8}, 600, None, None, {}, {}),
        "terminal-bench-science": ({"long": 12, "long-dev": 3}, 3000, 8.0, 100_000, {"long": 8}, {"long": 7}),
    }
    for source, quota in quotas.items():
        assert set(quota.splits) <= set(SPLITS)
        assert quota.total <= len(candidates(source, config))


def test_terminal_bench_science_lists_every_task_at_its_ref_once_as_a_candidate_or_an_exclude():
    config = CONFIG
    section = config["sources"]["terminal-bench-science"]
    names = [task.name for task in candidates("terminal-bench-science", config)]
    assert names == sorted(names)
    assert len(names) + len(section["exclude"]) == 70
    assert all(reason for reason in section["exclude"].values())


def test_only_the_long_tier_asks_for_the_handoff_note():
    assert [source for source in SOURCES if handoffs(source, CONFIG)] == ["terminal-bench-science"]


def test_only_errands_continues_one_session_across_steps_and_skips_calibration():
    assert [source for source in SOURCES if resumes(source, CONFIG)] == ["errands"]
    assert {source: pinned_split(source, CONFIG) for source in SOURCES if pinned_split(source, CONFIG)} == {
        "errands": "errands"
    }
    assert "errands" in SPLITS


def test_errands_has_two_multi_step_tasks_and_every_other_task_has_one_step():
    errands = candidates("errands", CONFIG)
    assert [task.name for task in errands] == ["side-projects", "home-admin"]
    assert all(10 <= task.steps <= 14 for task in errands)
    assert Task("swe-rebench", "ArcadeData__arcadedb-4411").steps == 1


def test_a_by_peak_selection_takes_a_large_prompt_within_the_cost_and_time_caps_solved_or_not():
    science = selections(CONFIG)["terminal-bench-science"]
    run = {"status": "unsolved", "cost_usd": 8.0, "agent_sec": 3000, "peak_prompt_tokens": 100_000}
    assert science.qualifies(run)
    assert not science.qualifies(run | {"peak_prompt_tokens": 99_999})
    assert not science.qualifies(run | {"peak_prompt_tokens": None})
    assert not science.qualifies(run | {"cost_usd": 8.01})
    assert not science.qualifies(run | {"cost_usd": None})
    assert not science.qualifies(run | {"agent_sec": 3600})
    assert not science.qualifies(run | {"agent_sec": None})
    assert not selections(CONFIG)["shellbench"].qualifies(run | {"agent_sec": 60})


def test_the_committed_frozen_json_holds_the_guard_tasks_copied_from_epsilon_and_the_pinned_errands():
    frozen = json.loads(PALIMPSEST.frozen.read_text(encoding="utf-8"))
    assert sorted(frozen["sources"]) == ["automationbench", "errands", "shellbench", "swe-rebench"]
    assert {source["copied_from"]["sha256"] for name, source in frozen["sources"].items() if name != "errands"} == {
        "e3ef0deb7ad33b3d89962f7620229a99e7cb08fce96445b9673370a12a123af3"
    }
    assert "no calibration" in frozen["sources"]["errands"]["rule"]
    splits = {}
    for task in frozen["tasks"]:
        splits[(task["source"], task["split"])] = splits.get((task["source"], task["split"]), 0) + 1
    assert splits == {
        ("automationbench", "dev"): 6,
        ("automationbench", "heldout"): 8,
        ("shellbench", "heldout"): 8,
        ("swe-rebench", "dev"): 4,
        ("swe-rebench", "heldout"): 8,
        ("errands", "errands"): 2,
    }


def test_frozen_json_pins_every_errands_task_as_it_is_now():
    frozen = json.loads(PALIMPSEST.frozen.read_text(encoding="utf-8"))
    pinned = {entry["task"]: entry for entry in frozen["tasks"] if entry["source"] == "errands"}
    assert sorted(pinned) == sorted(task.name for task in candidates("errands", CONFIG))
    for task in candidates("errands", CONFIG):
        assert (pinned[task.name]["split"], pinned[task.name]["task_digest"]) == (
            "errands",
            harbor_io.task_digest(task, CONFIG),
        )


def harbor_agent_timeout(config: dict, own: float | None) -> float | None:
    """The agent timeout Harbor's trial resolves for a task whose task.toml sets `own`."""
    agent = JobConfig.model_validate(config).agents[0]
    trial = SimpleNamespace(
        config=SimpleNamespace(agent=agent, agent_timeout_multiplier=None, timeout_multiplier=1.0),
        task=SimpleNamespace(config=SimpleNamespace(agent=SimpleNamespace(timeout_sec=own))),
    )
    trial._resolve_timeout_sec = functools.partial(Trial._resolve_timeout_sec, trial)
    return Trial._compute_agent_timeout_sec(trial)


def test_an_errands_step_keeps_its_own_timeout_and_the_run_gets_the_source_cap_once_per_step(tmp_path):
    plan = {
        "model": "claude-sonnet-5-5",
        "package": "pi-palimpsest",
        "token_file": "unused",
        "arms": {"baseline": {"pi": "default", "settings": {}}},
    }
    run = {
        "key": {"task": "errands:side-projects", "arm": "baseline", "rep": 1, "model": "m"},
        "source": "errands",
        "name": "side-projects",
    }
    job = supervisor.job_config(plan, run, tmp_path, CONFIG)[0]
    assert harbor_agent_timeout(job, 600) == 600
    assert job["agents"][0]["resume_trajectory"] and "handoff" not in job["agents"][0]["kwargs"]
    assert supervisor.wall_cap(Task("errands", "side-projects"), CONFIG) == 900 * 14 + supervisor.SLACK_SEC
