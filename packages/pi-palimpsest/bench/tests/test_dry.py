import json

import pytest

import dry
from palimpsest_agent import PRICES, PROBE
from stub import USAGE, fingerprint

TOKEN = "sk-ant-oat01-test"
MODEL = "claude-sonnet-5-5"
PALIMPSEST = {"palimpsest": "worktree", "commit": None, "tree": "0" * 40, "package": "x.tar", "sha256": "0"}
STOCK = {"pi": "default", "settings": {}}


def outcome(tmp_path, *, status_line: str | None, probe_asked: bool, probe: str | None, steps: int = 1,
            edited: bool = False, files: int = 1) -> dry.Outcome:
    """A dry run's capture and trial as the stub and Harbor leave them: for each step, a request the stub answers with
    a tool call, then an answer. An edit at the second step replaces the first tool result in the requests after it.

    Harbor gives each step of several its own agent dir, with that step's pi.txt and the session as it stood then."""
    capture, job = tmp_path / "capture", tmp_path / "job"
    capture.mkdir()
    tools = [{"name": name} for name in ("read", "bash", "edit", "write")]
    used = [USAGE[0]] + [USAGE[1]] * (2 * steps - 1)
    messages, sent = [], []
    for step in range(steps):
        ask = (f"{PROBE}\n\n" if probe_asked and step == 0 else "") + f"request {step + 1}"
        messages.append({"role": "user", "content": [{"type": "text", "text": ask}]})
        sent.append(("tool_use", list(messages)))
        call = f"toolu_stub{2 * step}"
        status = {"type": "text", "text": f"[palimpsest] context 9k / 1M tokens | file /tmp/p/{step % files}/c.jsonl"}
        result = [{"type": "text", "text": "root"}, *([status] if status_line == "in result" else [])]
        messages += [{"role": "assistant", "content": [{"type": "tool_use", "id": call, "name": "bash", "input": {}}]},
                     {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call, "content": result}]}]
        if status_line == "after result":
            messages.append({"role": "user", "content": [status]})
        if edited and step == 1:
            # Pi sends a tool result's text as one string, and the first turn's status line still ends it.
            removed = "[result removed]" + (f"\n{first_status['text']}" if status_line == "in result" else "")
            messages[2] = {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_stub0",
                                                        "content": [{"type": "text", "text": removed}]}]}
        if step == 0:
            first_status = status
        sent.append(("text", list(messages)))
        messages.append({"role": "assistant", "content": [{"type": "text", "text": "Done."}]})
    entries, sessions = [], []
    for index, ((reply, request), usage) in enumerate(zip(sent, used)):
        record = {"method": "POST", "path": "/v1/messages", "headers": {}, "reply": reply, "usage": usage._asdict(),
                  "auth": {"scheme": "Bearer", "oauth": True, "sha256": fingerprint(TOKEN)},
                  "body": {"model": MODEL, "system": [{"text": "You are a coding agent."}], "tools": tools,
                           "messages": request}}
        (capture / f"{index:03}.json").write_text(json.dumps(record), encoding="utf-8")
        entries.append({"type": "message", "id": f"a{index}", "message": {
            "role": "assistant", "stopReason": "toolUse" if reply == "tool_use" else "stop",
            "usage": {"input": usage.input, "cacheRead": usage.cache_read, "cacheWrite": usage.cache_write}}})
        if reply == "tool_use":
            entries.append({"type": "message", "id": f"r{index}", "message": {"role": "toolResult"}})
            if edited and index == 2:
                entries.append({"type": "context_edit", "id": "e1", "targetId": "r0"})
        else:
            sessions.append(list(entries))
    prices = PRICES[MODEL]

    def agent_result(usages: list) -> dict:
        return {"n_input_tokens": sum(u.input + u.cache_read + u.cache_write for u in usages),
                "n_cache_tokens": sum(u.cache_read for u in usages), "n_output_tokens": sum(u.output for u in usages),
                "cost_usd": sum(u.input * prices[0] + u.output * prices[1] + u.cache_read * prices[2]
                                + u.cache_write * prices[3] for u in usages) / 1e6,
                "metadata": {"turns": len(usages), "cache_write_tokens": sum(u.cache_write for u in usages),
                             **({"probe": probe} if probe else {})}}

    trial = job / "trial"
    if steps == 1:
        agents, result = [trial / "agent"], {"agent_result": agent_result(used)}
    else:
        agents = [trial / "steps" / f"step-{step}" / "agent" for step in range(1, steps + 1)]
        result = {"step_results": [{"step_name": f"step-{step}", "agent_result": agent_result(used[2 * step - 2:2 * step])}
                                   for step in range(1, steps + 1)]}
    for directory, session in zip(agents, sessions):
        (directory / "pi" / "sessions").mkdir(parents=True)
        (directory / "pi" / "sessions" / "s.jsonl").write_text(
            "".join(json.dumps(entry) + "\n" for entry in session), encoding="utf-8")
        (directory / "pi.txt").write_text(json.dumps({"type": "agent_end"}) + "\n", encoding="utf-8")
    (trial / "result.json").write_text(json.dumps(result), encoding="utf-8")
    return dry.Outcome("t", job, capture)


@pytest.mark.parametrize("arm, status_line", [(PALIMPSEST, "in result"), (STOCK, None)])
def test_a_dry_run_passes_when_only_the_palimpsest_arm_reports_its_context(tmp_path, arm, status_line):
    run = outcome(tmp_path, status_line=status_line, probe_asked=False, probe=None)
    dry.check_agent(run, TOKEN, MODEL, [], arm)
    assert run.failures == []


@pytest.mark.parametrize("arm, status_line, failure", [
    (PALIMPSEST, None, "the request after the tool call has no '[palimpsest] context' line in a tool result"),
    (PALIMPSEST, "after result", "the request after the tool call has no '[palimpsest] context' line in a tool result"),
    (STOCK, "in result", "a stock arm's request carries a '[palimpsest] context' line"),
])
def test_a_dry_run_fails_when_the_status_line_is_where_it_should_not_be(tmp_path, arm, status_line, failure):
    run = outcome(tmp_path, status_line=status_line, probe_asked=False, probe=None)
    dry.check_agent(run, TOKEN, MODEL, [], arm)
    assert run.failures == [failure]


def test_a_probed_dry_run_asks_for_the_note_and_finds_it_missing(tmp_path):
    run = outcome(tmp_path, status_line="in result", probe_asked=True, probe="missing")
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, probe_asked=True)
    assert run.failures == []


@pytest.mark.parametrize("probe_asked, probe, failures", [
    (False, "missing", ["the handoff request is missing from the first message"]),
    (True, "missing", ["the handoff request is in the first message", "report probe='missing', expected None"]),
])
def test_a_dry_run_fails_when_the_probe_does_not_match_its_source(tmp_path, probe_asked, probe, failures):
    run = outcome(tmp_path, status_line="in result", probe_asked=probe_asked, probe=probe)
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, probe_asked=not probe_asked)
    assert run.failures == failures


def test_every_arm_declares_pi_s_own_tools_and_codemode_with_an_mcp_server():
    assert dry.declared_tools([]) == ["read", "bash", "edit", "write"]
    assert dry.declared_tools(["zapier"]) == ["read", "bash", "edit", "write", "codemode"]


@pytest.mark.parametrize("arm, status_line, edited", [(PALIMPSEST, "in result", True), (STOCK, None, False)])
def test_a_dry_run_of_several_steps_passes_when_palimpsest_keeps_its_file_and_edits_after_pi_restarts(
        tmp_path, arm, status_line, edited):
    run = outcome(tmp_path, status_line=status_line, probe_asked=False, probe=None, steps=3, edited=edited)
    dry.check_agent(run, TOKEN, MODEL, [], arm, steps=3)
    assert run.failures == []


def test_a_dry_run_of_several_steps_fails_when_the_edit_after_the_restart_did_not_apply(tmp_path):
    run = outcome(tmp_path, status_line="in result", probe_asked=False, probe=None, steps=3)
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, steps=3)
    assert run.failures == ["the edit at the second step did not apply: the first probe's result reads 'root'",
                            "report edits=0, expected 1"]


def test_a_dry_run_of_several_steps_fails_when_a_step_names_another_context_file(tmp_path):
    run = outcome(tmp_path, status_line="in result", probe_asked=False, probe=None, steps=3, edited=True, files=2)
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, steps=3)
    assert run.failures == ["the status lines name 2 context files, expected one across the steps"]


def test_a_dry_run_of_several_steps_fails_when_a_step_left_no_pi_log_or_pi_ended_in_an_error(tmp_path):
    run = outcome(tmp_path, status_line=None, probe_asked=False, probe=None, steps=2)
    (run.job_dir / "trial" / "steps" / "step-1" / "agent" / "pi.txt").unlink()
    (run.job_dir / "trial" / "steps" / "step-2" / "agent" / "pi.txt").write_text(
        json.dumps({"type": "message_end", "message": {"role": "assistant", "stopReason": "error",
                                                       "errorMessage": "Error: 529 overloaded"}}) + "\n")
    dry.check_agent(run, TOKEN, MODEL, [], STOCK, steps=2)
    assert run.failures == ["no pi.txt in ['steps/step-1/agent']",
                            "the supervisor reads the run as started=True, Pi errors ['Error: 529 overloaded'], "
                            "other output []"]


def test_a_dry_run_of_several_steps_names_each_step_without_a_status_line(tmp_path):
    run = outcome(tmp_path, status_line=None, probe_asked=False, probe=None, steps=2, edited=True)
    dry.check_agent(run, TOKEN, MODEL, [], PALIMPSEST, steps=2)
    assert run.failures[0] == ("the request after the tool call has no '[palimpsest] context' line in a tool result "
                               "(steps [1, 2])")
