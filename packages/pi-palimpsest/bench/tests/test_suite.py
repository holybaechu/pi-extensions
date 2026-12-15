from suite import (BENCH, SOURCES, SPLITS, Task, candidates, load, pinned_split, probes, resumes, selections,
                   swe_rebench_order)


def test_swe_rebench_candidates_follow_the_seeded_rule():
    config = load()
    excluded = config["sources"]["swe-rebench"]["exclude"]
    expected = [name for name in swe_rebench_order(config) if name not in excluded][:24]
    assert [task.name for task in candidates("swe-rebench", config)] == expected


def test_the_swe_rebench_pool_is_the_july_snapshot():
    pool = (BENCH / load()["sources"]["swe-rebench"]["pool"]).read_text(encoding="utf-8").split()
    assert len(pool) == len(set(pool)) == 111


def test_each_source_lists_its_candidates_with_no_excluded_task():
    config = load()
    expected = {"swe-rebench": 24, "shellbench": 20 - len(config["sources"]["shellbench"]["exclude"]),
                "automationbench": 24,
                "terminal-bench-science": 70 - len(config["sources"]["terminal-bench-science"]["exclude"])}
    for source, count in expected.items():
        names = [task.name for task in candidates(source, config)]
        assert len(names) == len(set(names)) == count
        assert not set(names) & set(config["sources"][source].get("exclude", []))
        assert all(name and not name.startswith("#") and " " not in name for name in names)


def test_every_source_but_a_pinned_one_has_a_freeze_quota_its_candidates_can_fill():
    config = load()
    quotas = selections(config)
    assert set(quotas) == set(SOURCES) - {"errands"}
    assert {source: (q.splits, q.max_agent_sec, q.max_cost_usd, q.min_peak_prompt_tokens, q.floors, q.fallback)
            for source, q in quotas.items()} == {
        "swe-rebench": ({"heldout": 8, "dev": 4}, 900, None, None, {}, {}),
        "automationbench": ({"heldout": 8, "dev": 6}, 600, None, None, {}, {}),
        "shellbench": ({"heldout": 8}, 600, None, None, {}, {}),
        "terminal-bench-science": ({"long": 12, "long-dev": 3}, 3000, 8.0, 100_000, {"long": 8}, {"long": 7}),
    }
    for source, quota in quotas.items():
        assert set(quota.splits) <= set(SPLITS)
        assert quota.total <= len(candidates(source, config))


def test_terminal_bench_science_lists_every_task_at_its_ref_once_as_a_candidate_or_an_exclude():
    config = load()
    section = config["sources"]["terminal-bench-science"]
    names = [task.name for task in candidates("terminal-bench-science", config)]
    assert names == sorted(names)
    assert len(names) + len(section["exclude"]) == 70
    assert all(reason for reason in section["exclude"].values())


def test_only_the_long_tier_asks_for_the_handoff_note():
    assert [source for source in SOURCES if probes(source)] == ["terminal-bench-science"]


def test_only_errands_continues_one_session_across_steps_and_skips_calibration():
    assert [source for source in SOURCES if resumes(source)] == ["errands"]
    assert {source: pinned_split(source) for source in SOURCES if pinned_split(source)} == {"errands": "errands"}
    assert "errands" in SPLITS


def test_errands_has_two_multi_step_tasks_and_every_other_task_has_one_step():
    errands = candidates("errands")
    assert [task.name for task in errands] == ["side-projects", "home-admin"]
    assert all(10 <= task.steps <= 14 for task in errands)
    assert Task("swe-rebench", "ArcadeData__arcadedb-4411").steps == 1


def test_a_by_peak_selection_takes_a_large_prompt_within_the_cost_and_time_caps_solved_or_not():
    science = selections()["terminal-bench-science"]
    run = {"status": "unsolved", "cost_usd": 8.0, "agent_sec": 3000, "peak_prompt_tokens": 100_000}
    assert science.qualifies(run)
    assert not science.qualifies(run | {"peak_prompt_tokens": 99_999})
    assert not science.qualifies(run | {"peak_prompt_tokens": None})
    assert not science.qualifies(run | {"cost_usd": 8.01})
    assert not science.qualifies(run | {"cost_usd": None})
    assert not science.qualifies(run | {"agent_sec": 3600})
    assert not science.qualifies(run | {"agent_sec": None})
    assert not selections()["shellbench"].qualifies(run | {"agent_sec": 60})
