"""Palimpsest's part of the bench: its status line, the edit a dry run applies through its context file, and its
smoke verdict.

Palimpsest ends the last tool result of a turn that ran tools with a status line naming the session's context file.
An edit to that file applies at the end of the turn, after Pi restarts too.
"""

from __future__ import annotations

import json
import re
import shlex

from pi_bench.dry import tool_results
from pi_bench.extension import DryRun, Extension
from pi_bench.session import Session
from pi_bench.stub import FIRST_CALL, is_request

# The start of Palimpsest's status line, as src/index.ts writes it.
STATUS_MARK = "[palimpsest] context"
CONTEXT_FILE = re.compile(r'\[palimpsest\] context [^|]*\| file ([^\s"\\]+)')
# The note Palimpsest adds after a new request, as src/index.ts writes it.
NOTE = "[palimpsest] Your context file is"


def is_note(message: dict) -> bool:
    content = message.get("content")
    text = content if isinstance(content, str) else "".join(part.get("text", "") for part in content or [])
    return message.get("role") == "user" and text.startswith(NOTE)


def edit_command(body: dict) -> str | None:
    """At the second request, a command that deletes the first probe's result from the context file a status line
    named; None before that, after it, or with no status line."""
    requests = [message for message in body.get("messages") or [] if is_request(message) and not is_note(message)]
    if len(requests) != 2 or not (found := CONTEXT_FILE.search(json.dumps(body))):
        return None
    path = shlex.quote(found.group(1))
    return f'grep -v \'"toolCallId":"{FIRST_CALL}"\' {path} > {path}.new && mv {path}.new {path}'


def result_text(body: dict, call: str) -> str | None:
    """The first text block of the tool result that answers this call, in a request."""
    for message in body.get("messages", []):
        for part in message.get("content") if isinstance(message.get("content"), list) else []:
            if part.get("type") == "tool_result" and part.get("tool_use_id") == call:
                content = part.get("content")
                return (
                    content
                    if isinstance(content, str)
                    else next((piece.get("text") for piece in content or [] if piece.get("type") == "text"), "")
                )
    return None


def dry_failures(run: DryRun) -> list[str]:
    """Only Palimpsest's arm ends a turn's tool results with its status line. Across steps, Pi restarts each time and
    the context file must carry over: the edit the stub makes at the second step applies, and the report counts it."""
    failures = []
    ours = "pi" not in run.arm
    answers = [record["body"] for record in run.records[1::2]]  # each request that carries a tool call's result
    missing = [step for step, body in enumerate(answers, 1) if STATUS_MARK not in tool_results(body)]
    if ours and (missing or not answers):
        failures.append(
            f"the request after the tool call has no {STATUS_MARK!r} line in a tool result"
            + (f" (steps {missing})" if run.steps > 1 else "")
        )
    if not ours and any(STATUS_MARK in json.dumps(record["body"].get("messages")) for record in run.records):
        failures.append(f"a stock arm's request carries a {STATUS_MARK!r} line")
    if ours and run.steps > 1 and run.records:
        if len(files := set(CONTEXT_FILE.findall(run.probe))) != 1:
            failures.append(f"the status lines name {len(files)} context files, expected one across the steps")
        # The status line is a session message of its own, so it still ends the removed result's turn.
        first = result_text(run.records[-1]["body"], FIRST_CALL)
        if first is None or first.partition(STATUS_MARK)[0].rstrip() != "[result removed]":
            failures.append(f"the edit at the second step did not apply: the first probe's result reads {first!r}")
    if ours and run.measured["edits"] != (want := int(run.steps > 1)):
        failures.append(f"report edits={run.measured['edits']!r}, expected {want!r}")
    return failures


def smoke_verdict(session: Session) -> str:
    """PASS when an edit applied, none was undone, and no request failed after the first."""
    if session.edits == 0:
        return "FAIL: no edit applied"
    if session.undos:
        return f"FAIL: {session.undos} {'edit' if session.undos == 1 else 'edits'} undone"
    if late := [error for error in session.request_errors if error.edits_before]:
        return f"FAIL: {len(late)} failed {'request' if len(late) == 1 else 'requests'} after the first edit"
    return "PASS"


EXTENSION = Extension(stub_command=edit_command, dry_failures=dry_failures, smoke_verdict=smoke_verdict)
