import json

from pi_bench import arms, freehand_proxy


def test_a_freehand_arm_runs_on_freehands_own_agent_with_its_commit():
    arm = {"freehand": "3a712af82a5a0f3f7097563b7dceae0489e2ed9e", "version": "0.1.5"}
    assert arms.agent_import(arm) == "pi_bench.freehand_agent:BenchFreehand"
    assert arms.agent_kwargs(arm) == {"commit": arm["freehand"]}
    assert arms.describe(arm) == "freehand (3a712af82a5a)"
    assert arms.agent_import({"pi": "default", "settings": {}}) == "pi_bench.pi_agent:ExtensionPi"


def test_the_freehand_arm_pins_the_commit_pyproject_names():
    assert arms.freehand_arm()["freehand"] == "3a712af82a5a0f3f7097563b7dceae0489e2ed9e"


def test_the_proxy_puts_the_identity_line_first_and_changes_nothing_else():
    body = {"model": "claude-sonnet-5-5", "system": "Freehand's prompt", "messages": [{"role": "user", "content": "x"}]}
    out = json.loads(freehand_proxy.with_identity(json.dumps(body).encode()))
    assert out["system"] == [
        {"type": "text", "text": freehand_proxy.IDENTITY},
        {"type": "text", "text": "Freehand's prompt"},
    ]
    assert {k: v for k, v in out.items() if k != "system"} == {k: v for k, v in body.items() if k != "system"}
    again = json.loads(freehand_proxy.with_identity(json.dumps(out).encode()))
    assert again["system"] == out["system"]
