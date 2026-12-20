"""What a run's Pi session files say about its context size, an extension's context edits and its failed requests.

An extension such as Palimpsest applies an edit as a run of `context_edit` entries at the end of a turn, and undoes
the last edit the same way at the end of a turn whose request failed. Pi appends `context_edit` entries of its own
before it retries a failed request, to drop that attempt: they target the failed assistant message and its tool
results, the turn's own messages, which an extension's edit never targets since it edits only earlier ones.

An edit changes the prompt from the first changed message on, so the request after it writes the cache again from
there instead of reading it. `edit_rewrite_tokens` counts that: what the request after an edit wrote to the cache, less
what its prompt added to the one before the edit once the edit's own cut is counted back. Sizes of the cut are the
JSON length of the content divided by 4, as Palimpsest's report sizes them.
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
    edit_rewrite_tokens: int = 0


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


def size(content: object) -> int:
    return len(json.dumps(content if content is not None else "", ensure_ascii=False, separators=(",", ":"))) // 4


def read(paths: Iterable[Path]) -> Session:
    return read_entries(entries(paths))


def read_entries(session_entries: Iterable[dict]) -> Session:
    peak, edits, undos, errors = None, 0, 0, []
    turn: set[str] = set()  # the last assistant message and the tool results after it
    failed = in_edit = False
    sizes: dict[str, int] = {}  # each message's content size, as the last edit left it
    last_prompt = None  # the last request's prompt, and the tokens edits cut from it since
    cut, rewrite = None, 0
    for entry in session_entries:
        message = entry.get("message") if entry.get("type") == "message" else None
        role = message.get("role") if isinstance(message, dict) else None
        if message is not None or entry.get("type") == "custom_message":
            sizes[entry.get("id")] = size(message.get("content") if message is not None else entry.get("content"))
        if entry.get("type") == "context_edit" and entry.get("targetId") not in turn:
            if not in_edit:
                undos, edits = (undos + 1, edits) if failed else (undos, edits + 1)
            in_edit = True
            replacement = entry.get("replacement")
            after = (
                size(replacement.get("content") if isinstance(replacement, dict) else replacement) if replacement else 0
            )
            target = entry.get("targetId")
            cut = (cut or 0) + sizes.get(target, 0) - after
            sizes[target] = after
            continue
        in_edit = False
        if role == "assistant":
            usage = message.get("usage") or {}
            prompt = sum(usage.get(field) or 0 for field in ("input", "cacheRead", "cacheWrite"))
            if prompt:
                if cut is not None and last_prompt is not None:
                    appended = max(prompt - (last_prompt - cut), 0)
                    rewrite += max((usage.get("cacheWrite") or 0) - appended, 0)
                last_prompt, cut = prompt, None
            peak = prompt if peak is None else max(peak, prompt)
            turn, failed = {entry.get("id")}, message.get("stopReason") == "error"
            if failed:
                text = str(message.get("errorMessage") or "").strip() or "no error message"
                status = STATUS.match(text)
                errors.append(RequestError(int(status.group(1)) if status else None, text.splitlines()[0][:300], edits))
        elif role == "toolResult":
            turn.add(entry.get("id"))
    return Session(peak, edits, undos, tuple(errors), rewrite)
