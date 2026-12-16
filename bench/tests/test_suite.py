import json

import pytest

from pi_bench import extension
from pi_bench import suite
from pi_bench.extension import HARNESS
from pi_bench.suite import PLAIN, SOURCES, TOOLS_FILE, Task, plain_drift, plain_required, sources


def test_the_swe_rebench_pool_is_the_july_snapshot():
    pool = (HARNESS / "data" / "swe-rebench-2026_07.txt").read_text(encoding="utf-8").split()
    assert len(pool) == len(set(pool)) == 111


def test_a_package_runs_the_sources_its_suite_names_in_the_harness_s_order():
    config = {"sources": {"errands": {}, "swe-rebench": {}}}
    assert sources(config) == ["swe-rebench", "errands"]
    assert set(SOURCES) >= {source for name in extension.names() for source in extension.load(name).suite["sources"]}


def test_only_an_automationbench_task_has_a_plain_build():
    cache = HARNESS / "automationbench" / "cache"
    assert Task("automationbench", "sales-503", tool_schemas=PLAIN).local_dir == cache / "tasks-plain" / "sales-503"
    assert Task("automationbench", "sales-503").local_dir == cache / "tasks" / "sales-503"
    assert Task("shellbench", "t1", tool_schemas=PLAIN).local_dir == Task("shellbench", "t1").local_dir
    assert Task("swe-rebench", "t2", tool_schemas=PLAIN).local_dir is None


TOOLS = {
    "tools": [{"name": "find", "parameters": {"properties": {"q": {}, "n": {"default": 5}}, "required": ["q", "n"]}}]
}


def test_plain_requires_the_parameters_upstream_gives_no_default_and_no_null_type():
    properties = {"q": {"type": "string"}, "n": {"default": 5}, "c": {"anyOf": [{"type": "string"}, {"type": "null"}]}}
    assert plain_required({"properties": properties, "required": ["q", "n", "c"]}) == ["q"]


@pytest.fixture
def builds(tmp_path, monkeypatch):
    """An AutomationBench task built twice, the plain build requiring only `q`."""
    monkeypatch.setitem(suite.LOCAL_TASKS, "automationbench", tmp_path / "tasks")
    monkeypatch.setitem(suite.PLAIN_TASKS, "automationbench", tmp_path / "tasks-plain")
    plain_tools = json.loads(json.dumps(TOOLS))
    plain_tools["tools"][0]["parameters"]["required"] = ["q"]
    for root, tools in (("tasks", TOOLS), ("tasks-plain", plain_tools)):
        (tmp_path / root / "t" / TOOLS_FILE).parent.mkdir(parents=True)
        (tmp_path / root / "t" / TOOLS_FILE).write_text(json.dumps(tools), encoding="utf-8")
        (tmp_path / root / "t" / "task.toml").write_text("", encoding="utf-8")
    return tmp_path / "tasks-plain" / "t"


def test_a_plain_build_that_only_requires_fewer_parameters_has_not_drifted(builds):
    assert plain_drift(Task("automationbench", "t")) == []
    assert plain_drift(Task("shellbench", "t")) == []


def rewrite_tools(build, change) -> None:
    tools = json.loads((build / TOOLS_FILE).read_text(encoding="utf-8"))
    change(tools["tools"][0]["parameters"])
    (build / TOOLS_FILE).write_text(json.dumps(tools), encoding="utf-8")


def test_a_plain_tool_whose_parameters_all_have_defaults_lists_none_required(builds):
    rewrite_tools(builds.parents[1] / "tasks" / "t", lambda p: (p["properties"].pop("q"), p.update(required=["n"])))
    rewrite_tools(builds, lambda p: (p["properties"].pop("q"), p.pop("required")))
    assert plain_drift(Task("automationbench", "t")) == []


WRONG_REQUIRED = f"t: {TOOLS_FILE} does not require exactly the parameters upstream gives no default"


@pytest.mark.parametrize(
    "edit, problem",
    [
        (lambda build: rewrite_tools(build, lambda p: p.update(required=["q", "n", "x"])), WRONG_REQUIRED),
        # As upstream's, which is no plain build, and with a parameter that has no default left out.
        (lambda build: rewrite_tools(build, lambda p: p.update(required=["q", "n"])), WRONG_REQUIRED),
        (lambda build: rewrite_tools(build, lambda p: p.pop("required")), WRONG_REQUIRED),
        (
            lambda build: rewrite_tools(build, lambda p: p["properties"].pop("n")),
            f"t: {TOOLS_FILE} differs beyond the required parameters",
        ),
        (
            lambda build: rewrite_tools(build, lambda p: p.update(properties=dict(reversed(p["properties"].items())))),
            f"t: {TOOLS_FILE} differs beyond the required parameters",
        ),
        (
            lambda build: (build / "task.toml").write_text("[agent]", encoding="utf-8"),
            "t: task.toml differs beyond the required parameters",
        ),
        (lambda build: (build / "extra.py").write_text("", encoding="utf-8"), "t: extra.py is in one build only"),
    ],
)
def test_a_plain_build_that_differs_in_anything_else_has_drifted(builds, edit, problem):
    edit(builds)
    assert plain_drift(Task("automationbench", "t")) == [problem]
