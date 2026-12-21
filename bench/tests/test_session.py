import json

import pytest

from pi_bench import session
from pi_bench.session import RequestError, Session

THINKING_400 = (
    '400 {"type":"error","error":{"type":"invalid_request_error",'
    '"message":"thinking blocks in the latest assistant message cannot be modified"}}'
)
OVERLOADED = '529 {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}'


def message(entry_id, role, stop=None, usage=None, error=None):
    body = {"role": role}
    if stop:
        body["stopReason"] = stop
    if usage:
        body["usage"] = dict(zip(("input", "output", "cacheRead", "cacheWrite"), usage))
    if error:
        body["errorMessage"] = error
    return {"type": "message", "id": entry_id, "message": body}


def edit(entry_id, target, content=None):
    return {
        "type": "context_edit",
        "id": entry_id,
        "targetId": target,
        "replacement": None if content is None else {"content": content},
    }


def status(entry_id):
    return {"type": "custom_message", "id": entry_id, "customType": "palimpsest", "content": "[palimpsest] context"}


# A read, an edit that drops it, a request that fails on the edited context so Palimpsest undoes the edit and Pi
# drops the failed attempt, an overload Pi retries on its own, then an answer.
SESSION = [
    {"type": "session", "id": "s1", "version": 3},
    message("u1", "user"),
    message("a1", "assistant", "toolUse", (5, 40, 0, 30_000)),
    message("r1", "toolResult"),
    status("c1"),
    message("a2", "assistant", "toolUse", (5, 60, 30_000, 400)),
    message("r2", "toolResult"),
    edit("e1", "r1"),
    edit("e2", "a1", "read the log"),
    status("c2"),
    message("a3", "assistant", "error", error=THINKING_400 + "\nat Anthropic.request"),
    edit("e3", "r1", "the log"),
    edit("e4", "a1", "read /root/app.log"),
    edit("e5", "a3"),
    message("a4", "assistant", "error", error=OVERLOADED),
    edit("e6", "a4"),
    message("a5", "assistant", "stop", (10, 30, 31_000, 100)),
]


def write(path, entries, junk=""):
    path.write_text("".join(json.dumps(entry) + "\n" for entry in entries) + junk, encoding="utf-8")
    return path


def test_the_session_gives_the_peak_prompt_palimpsest_s_edits_and_undos_and_each_failed_request(tmp_path):
    read = session.read([write(tmp_path / "s.jsonl", SESSION, junk="{not json\n")])
    assert read == Session(
        peak_prompt_tokens=31_110,
        edits=1,
        undos=1,
        request_errors=(RequestError(400, THINKING_400, 1), RequestError(529, OVERLOADED, 1)),
    )


def test_pi_s_own_omission_of_a_failed_attempt_counts_as_no_edit(tmp_path):
    retried = [
        message("a1", "assistant", "toolUse", (1, 1, 0, 10)),
        message("r1", "toolResult"),
        message("a2", "assistant", "error", error=OVERLOADED),
        edit("e1", "a2"),
        message("a3", "assistant", "stop", (1, 1, 10, 5)),
    ]
    assert session.read([write(tmp_path / "s.jsonl", retried)]) == Session(
        16, 0, 0, (RequestError(529, OVERLOADED, 0),)
    )


def test_edits_at_the_end_of_two_turns_count_as_two(tmp_path):
    entries = [
        message("a1", "assistant", "toolUse"),
        message("r1", "toolResult"),
        message("a2", "assistant", "toolUse"),
        message("r2", "toolResult"),
        edit("e1", "r1"),
        status("c1"),
        message("a3", "assistant", "toolUse"),
        message("r3", "toolResult"),
        edit("e2", "r2"),
        edit("e3", "a2"),
    ]
    assert session.read([write(tmp_path / "s.jsonl", entries)]).edits == 2


@pytest.mark.parametrize(
    "text, status",
    [
        (THINKING_400, 400),
        ("429 rate limited", 429),
        ("500", 500),
        ("Connection error.", None),
        ("1234 tokens over the limit", None),
        ("", None),
    ],
)
def test_a_failed_request_s_status_is_the_three_digits_it_opens_with(tmp_path, text, status):
    entries = [message("a1", "assistant", "error", error=text)]
    [error] = session.read([write(tmp_path / "s.jsonl", entries)]).request_errors
    assert error.status == status and error.message == (text or "no error message")


def test_a_run_with_no_session_has_no_peak_and_nothing_counted():
    assert session.read([]) == Session(None, 0, 0, ())


def test_the_request_after_an_edit_counts_the_cache_it_writes_again():
    big = "x" * 40_000  # 10,000 tokens and a few for the JSON around it
    entries = [
        message("u1", "user"),
        message("a1", "assistant", "toolUse", (2, 10, 5_000, 2_000)),
        {"type": "message", "id": "r1", "message": {"role": "toolResult", "content": [{"type": "text", "text": big}]}},
        message("a2", "assistant", "toolUse", (2, 10, 7_000, 10_000)),
        message("r2", "toolResult"),
        edit("e1", "r1"),
        # The prompt went from 17,002 to 7,025 tokens: 10,006 cut and 29 added, so 1,991 of the 2,020 written it could
        # have read.
        message("a3", "assistant", "toolUse", (5, 10, 5_000, 2_020)),
        message("r3", "toolResult"),
        # A request with no edit before it writes only what it appends, and counts nothing.
        message("a4", "assistant", "stop", (5, 10, 7_025, 500)),
    ]
    assert session.read_entries(entries).edit_rewrite_tokens == 1_991
