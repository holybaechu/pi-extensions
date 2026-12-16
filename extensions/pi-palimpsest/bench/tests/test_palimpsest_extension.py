import json

import pytest

from pi_bench import dry
from pi_bench.pi_agent import HANDOFF_REQUEST, PRICES
from pi_palimpsest import EXTENSION, edit_command, smoke_verdict
from pi_bench import session
from pi_bench.session import RequestError, Session
from pi_bench.stub import USAGE, fingerprint

TOKEN = "sk-ant-oat01-test"
MODEL = "claude-sonnet-5-5"
PALIMPSEST = {
    "extension": "pi-palimpsest",
    "ref": "worktree",
    "commit": "1" * 40,
    "tree": "0" * 40,
    "package": "x.tar",
    "sha256": "0",
}
STOCK = {"pi": "default", "settings": {}}
# What the stub's probe prints last: every arm's container has python3 and jq.
VERSIONS = "Python 3.12.3\njq-1.7.1"


def outcome(
    tmp_path,
    *,
    status_line: str | None,
    handoff_asked: bool,
    handoff: str | None,
    steps: int = 1,
    edited: bool = False,
    files: int = 1,
) -> dry.Outcome:
    """A dry run's capture and trial as the stub and Harbor leave them: for each step, a request the stub answers with
    a tool call, then an answer. An edit at the second step replaces the first tool result in the requests after it.

    Harbor gives each step of several its own agent dir, with that step's pi.txt and the session as it stood then."""
    capture, job = tmp_path / "capture", tmp_path / "job"
    capture.mkdir()
    tools = [{"name": name} for name in ("read", "bash", "edit", "write")]
    used = [USAGE[0]] + [USAGE[1]] * (2 * steps - 1)
    messages, sent = [], []

    def status_line_of(step: int) -> dict:
        return {"type": "text", "text": f"[palimpsest] context 9k / 1M tokens | file /tmp/p/{step % files}/c.jsonl"}

    for step in range(steps):
        ask = (f"{HANDOFF_REQUEST}\n\n" if handoff_asked and step == 0 else "") + f"request {step + 1}"
        messages.append({"role": "user", "content": [{"type": "text", "text": ask}]})
        sent.append(("tool_use", list(messages)))
        call = f"toolu_stub{2 * step}"
        status = status_line_of(step)
        result = [{"type": "text", "text": f"root\n{VERSIONS}"}, *([status] if status_line == "in result" else [])]
        messages += [
            {"role": "assistant", "content": [{"type": "tool_use", "id": call, "name": "bash", "input": {}}]},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call, "content": result}]},
        ]
        if status_line == "after result":
            messages.append({"role": "user", "content": [status]})
        if edited and step == 1:
            # Pi sends a tool result's text as one string, and the first turn's status line still ends it.
            removed = "[result removed]" + (f"\n{status_line_of(0)['text']}" if status_line == "in result" else "")
            messages[2] = {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "toolu_stub0",
                        "content": [{"type": "text", "text": removed}],
                    }
                ],
            }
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
            if edited and index == 2:
                entries.append({"type": "context_edit", "id": "e1", "targetId": "r0"})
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
    for directory, lines in zip(agents, sessions):
        (directory / "pi" / "sessions").mkdir(parents=True)
        (directory / "pi" / "sessions" / "s.jsonl").write_text(
            "".join(json.dumps(entry) + "\n" for entry in lines), encoding="utf-8"
        )
        (directory / "pi.txt").write_text(json.dumps({"type": "agent_end"}) + "\n", encoding="utf-8")
    (trial / "result.json").write_text(json.dumps(result), encoding="utf-8")
    return dry.Outcome("t", job, capture)


@pytest.mark.parametrize("arm, status_line", [(PALIMPSEST, "in result"), (STOCK, None)])
def test_a_dry_run_passes_when_only_the_palimpsest_arm_reports_its_context(tmp_path, arm, status_line):
    run = outcome(tmp_path, status_line=status_line, handoff_asked=False, handoff=None)
    dry.check_agent(run, TOKEN, MODEL, [], arm, EXTENSION)
    assert run.failures == []


@pytest.mark.parametrize(
    "arm, status_line, failure",
    [
        (PALIMPSEST, None, "the request after the tool call has no '[palimpsest] context' line in a tool result"),
        (
            PALIMPSEST,
            "after result",
            "the request after the tool call has no '[palimpsest] context' line in a tool result",
        ),
        (STOCK, "in result", "a stock arm's request carries a '[palimpsest] context' line"),
    ],
)
def test_a_dry_run_fails_when_the_status_line_is_where_it_should_not_be(tmp_path, arm, status_line, failure):
    run = outcome(tmp_path, status_line=status_line, handoff_asked=False, handoff=None)
    dry.check_agent(run, TOKEN, MODEL, [], arm, EXTENSION)
    assert run.failures == [failure]


def test_a_dry_run_asked_for_the_handoff_note_finds_it_missing_on_palimpsest_s_arm(tmp_path):
    run = outcome(tmp_path, status_line="in result", handoff_asked=True, handoff="missing")
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, EXTENSION, handoff_asked=True)
    assert run.failures == []


def test_palimpsest_s_arm_declares_pi_s_own_tools_and_codemode_with_an_mcp_server():
    assert dry.declared_tools(PALIMPSEST, [], EXTENSION) == ["read", "bash", "edit", "write"]
    assert dry.declared_tools(PALIMPSEST, ["zapier"], EXTENSION) == ["read", "bash", "edit", "write", "codemode"]


@pytest.mark.parametrize("arm, status_line, edited", [(PALIMPSEST, "in result", True), (STOCK, None, False)])
def test_a_dry_run_of_several_steps_passes_when_palimpsest_keeps_its_file_and_edits_after_pi_restarts(
    tmp_path, arm, status_line, edited
):
    run = outcome(tmp_path, status_line=status_line, handoff_asked=False, handoff=None, steps=3, edited=edited)
    dry.check_agent(run, TOKEN, MODEL, [], arm, EXTENSION, steps=3)
    assert run.failures == []


def test_a_dry_run_of_several_steps_fails_when_the_edit_after_the_restart_did_not_apply(tmp_path):
    run = outcome(tmp_path, status_line="in result", handoff_asked=False, handoff=None, steps=3)
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, EXTENSION, steps=3)
    assert run.failures == [
        f"the edit at the second step did not apply: the first probe's result reads {'root' + chr(10) + VERSIONS!r}",
        "report edits=0, expected 1",
    ]


def test_a_dry_run_of_several_steps_fails_when_a_step_names_another_context_file(tmp_path):
    run = outcome(tmp_path, status_line="in result", handoff_asked=False, handoff=None, steps=3, edited=True, files=2)
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, EXTENSION, steps=3)
    assert run.failures == ["the status lines name 2 context files, expected one across the steps"]


def test_a_dry_run_of_several_steps_fails_when_a_step_left_no_pi_log_or_pi_ended_in_an_error(tmp_path):
    run = outcome(tmp_path, status_line=None, handoff_asked=False, handoff=None, steps=2)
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
    dry.check_agent(run, TOKEN, MODEL, [], STOCK, EXTENSION, steps=2)
    assert run.failures == [
        "no pi.txt in ['steps/step-1/agent']",
        "the supervisor reads the run as started=True, Pi errors ['Error: 529 overloaded'], other output []",
    ]


def test_a_dry_run_of_several_steps_names_each_step_without_a_status_line(tmp_path):
    run = outcome(tmp_path, status_line=None, handoff_asked=False, handoff=None, steps=2, edited=True)
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, EXTENSION, steps=2)
    assert run.failures[0] == (
        "the request after the tool call has no '[palimpsest] context' line in a tool result (steps [1, 2])"
    )


def test_the_note_after_a_request_is_not_a_request_of_its_own():
    status = "ok\n[palimpsest] context 9,000 / 1,000,000 tokens | file /tmp/pi-palimpsest/s/context.jsonl"
    call = {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_stub0", "name": "bash"}]}
    result = {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_stub0", "content": status}]}
    done = {"role": "assistant", "content": [{"type": "text", "text": "done"}]}
    note = {
        "role": "user",
        "content": [
            {
                "type": "text",
                "text": "[palimpsest] Your context file is /tmp/pi-palimpsest/s/"
                "context.jsonl. These are its largest messages",
            }
        ],
    }
    messages = [{"role": "user", "content": "first"}, call, result, done, {"role": "user", "content": "second"}]
    assert edit_command({"messages": messages}) == edit_command({"messages": [*messages, note]}) is not None


def test_the_edit_command_waits_for_the_second_request_and_a_status_line():
    status = "[palimpsest] context 9k / 1M tokens | file /tmp/p/0/c.jsonl"
    call = {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_stub0", "name": "bash"}]}
    result = {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_stub0", "content": status}]}
    done = {"role": "assistant", "content": [{"type": "text", "text": "done"}]}
    first = [{"role": "user", "content": "first"}]
    assert edit_command({"messages": first}) is None
    assert (
        edit_command(
            {
                "messages": [
                    *first,
                    call,
                    {**result, "content": [{"type": "tool_result", "content": "ok"}]},
                    done,
                    {"role": "user", "content": "second"},
                ]
            }
        )
        is None
    )
    assert edit_command({"messages": [*first, call, result, done, {"role": "user", "content": "second"}]}) == (
        'grep -v \'"toolCallId":"toolu_stub0"\' /tmp/p/0/c.jsonl > /tmp/p/0/c.jsonl.new '
        "&& mv /tmp/p/0/c.jsonl.new /tmp/p/0/c.jsonl"
    )


THINKING_400 = (
    '400 {"type":"error","error":{"type":"invalid_request_error",'
    '"message":"thinking blocks in the latest assistant message cannot be modified"}}'
)
OVERLOADED = '529 {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}'


@pytest.mark.parametrize(
    "read, verdict",
    [
        (Session(20_000, 1, 0, ()), "PASS"),
        (Session(20_000, 2, 0, (RequestError(529, OVERLOADED, 0),)), "PASS"),
        (Session(20_000, 0, 0, ()), "FAIL: no edit applied"),
        (Session(None, 0, 0, ()), "FAIL: no edit applied"),
        (Session(20_000, 1, 1, (RequestError(400, THINKING_400, 1),)), "FAIL: 1 edit undone"),
        (Session(20_000, 3, 2, ()), "FAIL: 2 edits undone"),
        (Session(20_000, 1, 0, (RequestError(529, OVERLOADED, 1),)), "FAIL: 1 failed request after the first edit"),
        (Session(20_000, 1, 0, (RequestError(None, "x", 1),) * 2), "FAIL: 2 failed requests after the first edit"),
    ],
)
def test_the_smoke_verdict_passes_an_edit_kept_with_no_failed_request_after_it(read, verdict):
    assert smoke_verdict(read) == verdict


def test_a_session_whose_edit_was_undone_fails_the_smoke(tmp_path):
    entries = [
        {"type": "message", "id": "u1", "message": {"role": "user"}},
        {
            "type": "message",
            "id": "a1",
            "message": {
                "role": "assistant",
                "stopReason": "toolUse",
                "usage": {"input": 5, "cacheRead": 0, "cacheWrite": 30_000},
            },
        },
        {"type": "message", "id": "r1", "message": {"role": "toolResult"}},
        {
            "type": "message",
            "id": "a2",
            "message": {
                "role": "assistant",
                "stopReason": "toolUse",
                "usage": {"input": 5, "cacheRead": 30_000, "cacheWrite": 400},
            },
        },
        {"type": "message", "id": "r2", "message": {"role": "toolResult"}},
        {"type": "context_edit", "id": "e1", "targetId": "r1", "replacement": None},
        {
            "type": "message",
            "id": "a3",
            "message": {"role": "assistant", "stopReason": "error", "errorMessage": THINKING_400},
        },
        {"type": "context_edit", "id": "e2", "targetId": "r1", "replacement": {"content": "the log"}},
        {
            "type": "message",
            "id": "a4",
            "message": {
                "role": "assistant",
                "stopReason": "stop",
                "usage": {"input": 10, "cacheRead": 31_000, "cacheWrite": 100},
            },
        },
    ]
    path = tmp_path / "s.jsonl"
    path.write_text("".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8")
    assert smoke_verdict(session.read([path])) == "FAIL: 1 edit undone"
