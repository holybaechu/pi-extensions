import json
import subprocess

import pytest

from pi_bench import dry
from pi_bench.dry import Outcome, check_agent, missing_tools
from pi_bench.extension import Extension
from pi_bench.pi_agent import HANDOFF_REQUEST, PRICES
from pi_bench.stub import USAGE, fingerprint

PI_TOOLS = Extension()  # an extension that keeps Pi's own tools


@pytest.mark.parametrize(
    "probe, missing",
    [
        ("PATH=/usr/bin\nPython 3.12.3\njq-1.7\n", []),
        ("Python 3.12.3\nbash: jq: command not found\n", ["jq"]),
        # An env line naming a version, or the command echoed back, is not the tool answering.
        ("PYTHON_VERSION=3.12.3\n$ python3 --version\nbash: python3: command not found\njq-1.7.1\n", ["python3"]),
        ("Python 3.12 is not installed\njq-1: command not found\n", ["python3", "jq"]),
        ("Python 3.11.2\r\njq-1.6-1-a5b5cbe\r\n", []),
        ("", ["python3", "jq"]),
    ],
)
def test_missing_tools_reads_each_tools_version_line(probe, missing):
    assert missing_tools(probe) == missing


def captured(tmp_path, tools: list[str], messages: list[dict] | None = None):
    """An Outcome whose endpoint saw a tool call then an answer, each declaring these tools."""
    capture = tmp_path / "capture"
    capture.mkdir()
    for number, reply in enumerate(("tool_use", "text"), start=1):
        body = {
            "model": "m",
            "system": "",
            "tools": [{"name": name, "input_schema": {}} for name in tools],
            "messages": messages or [],
        }
        record = {"path": "/v1/messages", "headers": {}, "auth": {}, "body": body, "reply": reply}
        (capture / f"{number:04d}.json").write_text(json.dumps(record), encoding="utf-8")
    return Outcome("x", tmp_path / "job", capture)


@pytest.mark.parametrize(
    "tools, declared",
    [
        (["read", "bash", "edit", "write", "mcp__zapier__gmail_find_email"], True),
        (["read", "bash", "edit", "write"], False),
        (["read", "bash", "edit", "write", "mcp__other__gmail_find_email"], False),
    ],
)
def test_a_direct_arm_passes_only_when_its_requests_declare_the_task_mcp_tools(tmp_path, tools, declared):
    outcome = captured(tmp_path, tools)
    check_agent(outcome, "t", "m", ["zapier"], {"pi": "direct", "settings": {}, "exposure": "direct"}, PI_TOOLS)
    assert ("declares none of the zapier MCP server's tools" not in outcome.failures) == declared
    assert not [failure for failure in outcome.failures if failure.startswith("declares tools")]


@pytest.mark.parametrize(
    "tools, arm, servers, stray",
    [
        (
            ["read", "bash", "edit", "write", "codemode", "mcp__zapier__find"],
            {"pi": "default", "settings": {}},
            ["zapier"],
            ["mcp__zapier__find"],
        ),
        # A direct arm declares its task servers' tools, and no other server's.
        (
            ["read", "bash", "edit", "write", "mcp__zapier__find", "mcp__other__find"],
            {"pi": "direct", "settings": {}, "exposure": "direct"},
            ["zapier"],
            ["mcp__other__find"],
        ),
        (
            ["read", "bash", "edit", "write", "mcp__zapier__find"],
            {"pi": "direct", "settings": {}, "exposure": "direct"},
            [],
            ["mcp__zapier__find"],
        ),
    ],
)
def test_an_arm_must_not_declare_mcp_tools_it_does_not_reach_directly(tmp_path, tools, arm, servers, stray):
    outcome = captured(tmp_path, tools)
    check_agent(outcome, "t", "m", servers, arm, PI_TOOLS)
    assert f"declares MCP tools {stray}, expected none of them" in outcome.failures


def test_a_direct_arm_must_not_declare_codemode(tmp_path):
    tools = ["read", "bash", "edit", "write", "codemode", "mcp__zapier__find"]
    outcome = captured(tmp_path, tools)
    check_agent(outcome, "t", "m", ["zapier"], {"pi": "direct", "settings": {}, "exposure": "direct"}, PI_TOOLS)
    assert f"declares tools {tools}, expected ['read', 'bash', 'edit', 'write']" in outcome.failures


@pytest.mark.parametrize(
    "asked, first, failure",
    [
        (True, f"{HANDOFF_REQUEST}\n\ndo it", None),
        (True, "do it", "the handoff request is missing from the first message"),
        (False, f"{HANDOFF_REQUEST}\n\ndo it", "the handoff request is in the first message"),
        (False, "do it", None),
    ],
)
def test_dry_checks_the_handoff_request_reaches_the_model_only_where_the_source_asks_for_it(
    tmp_path, asked, first, failure
):
    outcome = captured(tmp_path, ["read", "bash", "edit", "write"], [{"role": "user", "content": first}])
    check_agent(outcome, "sk-ant-oat-dry", "m", [], {"pi": "default", "settings": {}}, PI_TOOLS, handoff_asked=asked)
    handoff = [line for line in outcome.failures if line.startswith("the handoff")]
    assert handoff == ([failure] if failure else [])


TOKEN = "sk-ant-oat01-test"
MODEL = "claude-sonnet-5-5"
STOCK = {"pi": "default", "settings": {}}
PROBED = "root\nPython 3.12.3\njq-1.7.1\n"


def outcome(tmp_path, *, steps: int = 1, handoff_asked: bool = False, handoff: str | None = None) -> dry.Outcome:
    """A dry run's capture and trial as the stub and Harbor leave them: for each step, a request the stub answers with
    a tool call, then an answer. Harbor gives each step of several its own agent dir, with that step's pi.txt and the
    session as it stood then."""
    capture, job = tmp_path / "capture", tmp_path / "job"
    capture.mkdir()
    tools = [{"name": name} for name in ("read", "bash", "edit", "write")]
    used = [USAGE[0]] + [USAGE[1]] * (2 * steps - 1)
    messages, sent = [], []
    for step in range(steps):
        ask = (f"{HANDOFF_REQUEST}\n\n" if handoff_asked and step == 0 else "") + f"request {step + 1}"
        messages.append({"role": "user", "content": [{"type": "text", "text": ask}]})
        sent.append(("tool_use", list(messages)))
        call = f"toolu_stub{2 * step}"
        messages += [
            {"role": "assistant", "content": [{"type": "tool_use", "id": call, "name": "bash", "input": {}}]},
            {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": call, "content": [{"type": "text", "text": PROBED}]}
                ],
            },
        ]
        sent.append(("text", list(messages)))
        messages.append({"role": "assistant", "content": [{"type": "text", "text": "Done."}]})
    entries, sessions = [], []
    for index, ((reply, request), usage) in enumerate(zip(sent, used)):
        record = {
            "method": "POST",
            "path": "/v1/messages",
            "headers": {},
            "reply": reply,
            "usage": usage._asdict(),
            "auth": {"scheme": "Bearer", "oauth": True, "sha256": fingerprint(TOKEN)},
            "body": {
                "model": MODEL,
                "system": [{"text": "You are a coding agent."}],
                "tools": tools,
                "messages": request,
            },
        }
        (capture / f"{index:03}.json").write_text(json.dumps(record), encoding="utf-8")
        entries.append(
            {
                "type": "message",
                "id": f"a{index}",
                "message": {
                    "role": "assistant",
                    "stopReason": "toolUse" if reply == "tool_use" else "stop",
                    "usage": {"input": usage.input, "cacheRead": usage.cache_read, "cacheWrite": usage.cache_write},
                },
            }
        )
        if reply == "tool_use":
            entries.append({"type": "message", "id": f"r{index}", "message": {"role": "toolResult"}})
        else:
            sessions.append(list(entries))
    prices = PRICES[MODEL]

    def agent_result(usages: list) -> dict:
        return {
            "n_input_tokens": sum(u.input + u.cache_read + u.cache_write for u in usages),
            "n_cache_tokens": sum(u.cache_read for u in usages),
            "n_output_tokens": sum(u.output for u in usages),
            "cost_usd": sum(
                u.input * prices[0] + u.output * prices[1] + u.cache_read * prices[2] + u.cache_write * prices[3]
                for u in usages
            )
            / 1e6,
            "metadata": {
                "turns": len(usages),
                "cache_write_tokens": sum(u.cache_write for u in usages),
                **({"handoff": handoff} if handoff else {}),
            },
        }

    trial = job / "trial"
    if steps == 1:
        agents, result = [trial / "agent"], {"agent_result": agent_result(used)}
    else:
        agents = [trial / "steps" / f"step-{step}" / "agent" for step in range(1, steps + 1)]
        result = {
            "step_results": [
                {"step_name": f"step-{step}", "agent_result": agent_result(used[2 * step - 2 : 2 * step])}
                for step in range(1, steps + 1)
            ]
        }
    for directory, session in zip(agents, sessions):
        (directory / "pi" / "sessions").mkdir(parents=True)
        (directory / "pi" / "sessions" / "s.jsonl").write_text(
            "".join(json.dumps(entry) + "\n" for entry in session), encoding="utf-8"
        )
        (directory / "pi.txt").write_text(json.dumps({"type": "agent_end"}) + "\n", encoding="utf-8")
    (trial / "result.json").write_text(json.dumps(result), encoding="utf-8")
    return dry.Outcome("t", job, capture)


@pytest.mark.parametrize("steps", [1, 3])
def test_a_dry_run_passes_when_the_report_reads_what_the_stub_answered(tmp_path, steps):
    run = outcome(tmp_path, steps=steps)
    dry.check_agent(run, TOKEN, MODEL, [], STOCK, PI_TOOLS, steps=steps)
    assert run.failures == []


def test_a_dry_run_asked_for_the_note_finds_it_missing(tmp_path):
    run = outcome(tmp_path, handoff_asked=True, handoff="missing")
    dry.check_agent(run, TOKEN, MODEL, [], STOCK, PI_TOOLS, handoff_asked=True)
    assert run.failures == []


def test_a_dry_run_fails_when_the_report_reads_a_handoff_grade_no_one_asked_for(tmp_path):
    run = outcome(tmp_path, handoff="missing")
    dry.check_agent(run, TOKEN, MODEL, [], STOCK, PI_TOOLS)
    assert run.failures == ["report handoff='missing', expected None"]


def test_a_dry_run_fails_when_a_step_s_requests_are_missing_from_what_the_report_reads(tmp_path):
    run = outcome(tmp_path, steps=2)
    result = json.loads((run.job_dir / "trial" / "result.json").read_text())
    result["step_results"][1]["agent_result"] = None
    (run.job_dir / "trial" / "result.json").write_text(json.dumps(result))
    dry.check_agent(run, TOKEN, MODEL, [], STOCK, PI_TOOLS, steps=2)
    assert [line.split("=")[0] for line in run.failures] == [
        "report input_tokens",
        "report cache_read_tokens",
        "report cache_write_tokens",
        "report output_tokens",
        "report turns",
        "report cost_usd",
    ]


def test_a_dry_run_of_several_steps_fails_when_a_step_left_no_pi_log_or_pi_ended_in_an_error(tmp_path):
    run = outcome(tmp_path, steps=2)
    (run.job_dir / "trial" / "steps" / "step-1" / "agent" / "pi.txt").unlink()
    (run.job_dir / "trial" / "steps" / "step-2" / "agent" / "pi.txt").write_text(
        json.dumps(
            {
                "type": "message_end",
                "message": {"role": "assistant", "stopReason": "error", "errorMessage": "Error: 529 overloaded"},
            }
        )
        + "\n"
    )
    dry.check_agent(run, TOKEN, MODEL, [], STOCK, PI_TOOLS, steps=2)
    assert run.failures == [
        "no pi.txt in ['steps/step-1/agent']",
        "the supervisor reads the run as started=True, Pi errors ['Error: 529 overloaded'], other output []",
    ]


@pytest.mark.parametrize(
    ("security", "expected"),
    [
        ("[name=seccomp,profile=builtin name=cgroupns]", "http://172.17.0.1:4000"),
        ("[name=seccomp,profile=builtin name=rootless name=cgroupns]", "http://10.1.2.3:4000"),
    ],
)
def test_the_stub_is_the_bridge_gateway_except_under_rootless_docker(monkeypatch, security, expected):
    answers = {
        "{{.OperatingSystem}}": "Arch Linux",
        "{{.SecurityOptions}}": security,
        "{{(index .IPAM.Config 0).Gateway}}": "172.17.0.1",
    }

    def run(args, **_):
        return subprocess.CompletedProcess(args, 0, stdout=answers[args[-1]] + "\n")

    monkeypatch.setattr(dry.sys, "platform", "linux")
    monkeypatch.setattr(dry.subprocess, "run", run)
    monkeypatch.setattr(dry, "outbound_address", lambda: "10.1.2.3")
    assert dry.host_url(4000) == expected
