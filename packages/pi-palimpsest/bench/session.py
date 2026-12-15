"""What a run's Pi session files say about its context size, Palimpsest's edits and its failed requests.

Palimpsest applies an edit as a run of `context_edit` entries at the end of the turn the agent edited its file in,
and undoes the last edit the same way at the end of a turn whose request failed. Pi appends `context_edit` entries
of its own before it retries a failed request, to drop that attempt: they target the failed assistant message and its
tool results, the turn's own messages, which Palimpsest never targets since its file holds only earlier ones.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

# Anthropic's API errors read `400 {"type":"error",...}`: the HTTP status first, as its SDK writes them.
STATUS = re.compile(r"^(\d{3})(?=[\s{]|$)")


@dataclass(frozen=True)
class RequestError:
    status: int | None
    message: str  # its first line
    edits_before: int


@dataclass(frozen=True)
class Session:
    peak_prompt_tokens: int | None
    edits: int
    undos: int
    request_errors: tuple[RequestError, ...]


def entries(paths: Iterable[Path]) -> list[dict]:
    out = []
    for path in paths:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                out.append(entry)
    return out


def read(paths: Iterable[Path]) -> Session:
    peak, edits, undos, errors = None, 0, 0, []
    turn: set[str] = set()  # the last assistant message and the tool results after it
    failed = in_edit = False
    for entry in entries(paths):
        message = entry.get("message") if entry.get("type") == "message" else None
        role = message.get("role") if isinstance(message, dict) else None
        if entry.get("type") == "context_edit" and entry.get("targetId") not in turn:
            if not in_edit:
                undos, edits = (undos + 1, edits) if failed else (undos, edits + 1)
            in_edit = True
            continue
        in_edit = False
        if role == "assistant":
            usage = message.get("usage") or {}
            prompt = sum(usage.get(field) or 0 for field in ("input", "cacheRead", "cacheWrite"))
            peak = prompt if peak is None else max(peak, prompt)
            turn, failed = {entry.get("id")}, message.get("stopReason") == "error"
            if failed:
                text = str(message.get("errorMessage") or "").strip() or "no error message"
                status = STATUS.match(text)
                errors.append(RequestError(int(status.group(1)) if status else None, text.splitlines()[0][:300], edits))
        elif role == "toolResult":
            turn.add(entry.get("id"))
    return Session(peak, edits, undos, tuple(errors))


def smoke_verdict(session: Session) -> str:
    """PASS when an edit applied, none was undone, and no request failed after the first."""
    if session.edits == 0:
        return "FAIL: no edit applied"
    if session.undos:
        return f"FAIL: {session.undos} {'edit' if session.undos == 1 else 'edits'} undone"
    if late := [error for error in session.request_errors if error.edits_before]:
        return f"FAIL: {len(late)} failed {'request' if len(late) == 1 else 'requests'} after the first edit"
    return "PASS"
