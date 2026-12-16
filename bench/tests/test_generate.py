import copy
import importlib.util
import json
import random
from collections import Counter

import pytest

from pi_bench import extension
from pi_bench.extension import HARNESS

spec = importlib.util.spec_from_file_location("generate", HARNESS / "automationbench" / "generate.py")
generate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate)


def gmail_find_email(world, query: str, label: str | None = None, max_results: int = 10) -> str: ...


def gmail_list_labels(world, include_hidden: bool = False) -> str: ...


def schema(**properties) -> dict:
    """A tool's parameters as upstream's strict schemas give them: every one required, no null default."""
    return {
        "properties": properties,
        "required": list(properties),
        "title": "args",
        "type": "object",
        "additionalProperties": False,
    }


UPSTREAM = {
    "gmail_find_email": {
        "name": "gmail_find_email",
        "description": "Find emails.",
        "parameters": schema(
            query={"type": "string"},
            label={"anyOf": [{"type": "string"}, {"type": "null"}]},
            max_results={"default": 10, "type": "integer"},
        ),
    },
    "gmail_list_labels": {
        "name": "gmail_list_labels",
        "description": "List labels.",
        "parameters": schema(include_hidden={"default": False, "type": "boolean"}),
    },
}


def without_required(tool: dict) -> dict:
    return {**tool, "parameters": {k: v for k, v in tool["parameters"].items() if k != "required"}}


def test_a_plain_schema_requires_only_the_parameters_with_no_default_and_changes_nothing_else():
    upstream = copy.deepcopy(UPSTREAM)
    plain = generate.plain_defs(upstream, [gmail_find_email, gmail_list_labels])
    assert plain["gmail_find_email"]["parameters"]["required"] == ["query"]
    # A tool whose every parameter has a default requires none, and says so as pydantic does: no `required` key.
    assert "required" not in plain["gmail_list_labels"]["parameters"]
    assert {name: without_required(tool) for name, tool in plain.items()} == {
        name: without_required(tool) for name, tool in UPSTREAM.items()
    }
    # The tool's text changes only in its required list, which keeps its place.
    assert list(plain["gmail_find_email"]["parameters"]) == list(UPSTREAM["gmail_find_email"]["parameters"])
    assert upstream == UPSTREAM


TOOL = "gmail_send_email"
DEFS = {TOOL: {"name": TOOL, "description": "Send an email.", "parameters": {}}}


def row(domain: str, example_id: int, request: str) -> dict:
    info = {"task_name": f"{domain}.t{example_id}", "initial_state": {}, "zapier_tools": [TOOL], "assertions": []}
    return {"example_id": example_id, "info": json.dumps(info), "prompt": [{"role": "user", "content": request}]}


def world(sizes: dict[str, int] | None = None, requests: dict[str, str] | None = None) -> dict:
    tasks = {}
    for index, domain in enumerate(generate.DOMAINS):
        for n in range((sizes or {}).get(domain, 12)):
            name = f"{domain}-{100 * index + n}"
            tasks[name] = generate.Task(
                row(domain, 100 * index + n, (requests or {}).get(name, "Send the weekly note."))
            )
    return tasks


def names(tasks) -> list[str]:
    return [t.name for t in tasks]


def test_confirm_picks_eight_tasks_none_a_candidate_whatever_order_the_rows_come_in():
    tasks = world()
    picked = names(generate.pick_confirm(tasks, DEFS))
    assert len(picked) == len(set(picked)) == 8
    assert not set(picked) & set(names(generate.pick_candidates(tasks, DEFS)))
    assert names(generate.pick_confirm(dict(reversed(tasks.items())), DEFS)) == picked


def test_confirm_continues_each_domains_seeded_shuffle_right_after_its_candidates():
    tasks = world()
    candidates, picked = generate.pick_candidates(tasks, DEFS), generate.pick_confirm(tasks, DEFS)
    for domain in generate.DOMAINS:
        shuffle = sorted((t for t in tasks.values() if t.domain == domain), key=lambda t: t.example_id)
        random.Random(f"{generate.SEED}:{domain}").shuffle(shuffle)
        drawn = [t.name for t in candidates + picked if t.domain == domain]
        assert drawn == names(shuffle[: len(drawn)])


def test_confirm_takes_one_task_per_domain_a_round_in_the_same_order_each_round():
    domains = [t.domain for t in generate.pick_confirm(world(), DEFS)]
    assert sorted(domains[:6]) == sorted(generate.DOMAINS)
    assert domains[6:] == domains[:2]


def test_a_domain_with_nothing_past_its_candidates_drops_out_of_the_rounds():
    quota = Counter(t.domain for t in generate.pick_candidates(world(), DEFS))
    tasks = world({"hr": quota["hr"], "finance": quota["finance"]})
    domains = [t.domain for t in generate.pick_confirm(tasks, DEFS)]
    assert len(domains) == 8 and not {"hr", "finance"} & set(domains)


def test_a_pick_with_no_fixed_oracle_gives_way_to_the_next_in_its_domain_and_leaves_the_candidates(monkeypatch):
    tasks = world()
    candidates, before = names(generate.pick_candidates(tasks, DEFS)), generate.pick_confirm(tasks, DEFS)
    monkeypatch.setattr(generate, "NO_FIXED_ORACLE", {before[0].name: "random ids"})
    after = generate.pick_confirm(tasks, DEFS)
    assert before[0].name not in names(after)
    assert [t.domain for t in after] == [t.domain for t in before]
    assert names(generate.pick_candidates(tasks, DEFS)) == candidates


def test_a_task_with_a_telltale_is_never_drawn():
    tasks = world(requests={name: "Post the score to the channel." for name in world() if name.startswith("hr-")})
    drawn = generate.pick_candidates(tasks, DEFS) + generate.pick_confirm(tasks, DEFS)
    assert len(drawn) == 32 - 3 and "hr" not in {t.domain for t in drawn}


def test_the_automationbench_draw_uses_the_seed_every_package_s_suite_records():
    for name in extension.names():
        assert generate.SEED == extension.load(name).suite["sources"]["swe-rebench"]["seed"], name


@pytest.mark.parametrize("count", [0, 3])
def test_confirm_takes_the_count_it_is_asked_for(count):
    assert len(generate.pick_confirm(world(), DEFS, count)) == count
