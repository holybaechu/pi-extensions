import json

from pi_bench import extension
from pi_bench.suite import SPLITS, candidates, confirm, selections, sources, swe_rebench_order

SHELLMODE = extension.load("pi-shellmode")
CONFIG = SHELLMODE.suite


def test_shellbench_confirms_on_every_candidate_and_terminal_bench_on_none():
    assert [task.name for task in confirm("shellbench", CONFIG)] == [
        task.name for task in candidates("shellbench", CONFIG)
    ]
    assert confirm("terminal-bench", CONFIG) == []


def test_swe_rebench_confirm_tasks_are_the_seeded_walk_right_after_the_candidates():
    config = CONFIG
    excluded = config["sources"]["swe-rebench"]["exclude"]
    walk = [name for name in swe_rebench_order(config) if name not in excluded]
    assert [task.name for task in confirm("swe-rebench", config)] == walk[24:32]


def test_drawn_confirm_tasks_are_no_candidate_and_no_frozen_task():
    frozen = {entry["task"] for entry in json.loads(SHELLMODE.frozen.read_text(encoding="utf-8"))["tasks"]}
    for source in ("swe-rebench", "automationbench"):
        names = [task.name for task in confirm(source, CONFIG)]
        assert len(names) == len(set(names)) == 8
        assert not set(names) & ({task.name for task in candidates(source, CONFIG)} | frozen)


def test_the_pinned_confirm_file_holds_every_confirm_task_and_no_other():
    pinned = json.loads((SHELLMODE.bench / "confirm.json").read_text(encoding="utf-8"))
    assert [(entry["source"], entry["task"]) for entry in pinned["tasks"]] == [
        (task.source, task.name) for source in sources(CONFIG) for task in confirm(source, CONFIG)
    ]
    assert {entry["split"] for entry in pinned["tasks"]} == {"confirm"}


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
        "terminal-bench": 16,
    }
    for source, count in expected.items():
        names = [task.name for task in candidates(source, config)]
        assert len(names) == len(set(names)) == count
        assert not set(names) & set(config["sources"][source].get("exclude", []))
        assert all(name and not name.startswith("#") and " " not in name for name in names)


def test_every_source_has_a_freeze_quota_its_candidates_can_fill():
    config = CONFIG
    quotas = selections(config)
    assert set(quotas) == set(sources(CONFIG))
    assert {source: (q.splits, q.max_agent_sec, q.max_cost_usd) for source, q in quotas.items()} == {
        "swe-rebench": ({"heldout": 8, "dev": 4}, 900, None),
        "automationbench": ({"heldout": 8, "dev": 6}, 600, None),
        "shellbench": ({"heldout": 8}, 600, None),
        "terminal-bench": ({"long": 2}, None, 3.0),
    }
    for source, quota in quotas.items():
        assert set(quota.splits) <= set(SPLITS)
        assert quota.total <= len(candidates(source, config))
