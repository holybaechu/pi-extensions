import json
import urllib.request

import pytest

from pi_bench.stub import USAGE, Stub


def post(stub: Stub, body: dict) -> list[dict]:
    request = urllib.request.Request(f"http://127.0.0.1:{stub.server_address[1]}/v1/messages",
                                     data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        text = response.read().decode()
    return [json.loads(line.removeprefix("data: ")) for line in text.splitlines() if line.startswith("data: ")]


@pytest.fixture
def stub(tmp_path):
    server = Stub(tmp_path / "capture", "agent", port=0)
    server.start()
    yield server
    server.shutdown()
    server.server_close()


def saved(stub: Stub) -> list[dict]:
    return [json.loads(path.read_text()) for path in sorted(stub.capture.glob("*.json"))]


def call(turn: int) -> list[dict]:
    return [{"role": "assistant", "content": [{"type": "tool_use", "id": f"toolu_stub{turn}", "name": "bash"}]},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"toolu_stub{turn}", "content": "ok"}]}]


def test_the_stub_answers_a_request_with_a_tool_call_then_text_and_saves_the_usage_of_each(stub):
    request = {"role": "user", "content": "tidy my downloads"}
    tools = [{"name": "bash"}]
    first = post(stub, {"model": "claude-sonnet-5-5", "messages": [request], "tools": tools})
    second = post(stub, {"model": "claude-sonnet-5-5", "messages": [request, *call(0)], "tools": tools})
    assert [event["type"] for event in first][:2] == ["message_start", "content_block_start"]
    assert first[1]["content_block"]["type"] == "tool_use"
    assert second[1]["content_block"]["type"] == "text"
    assert first[0]["message"]["usage"]["cache_creation_input_tokens"] == USAGE[0].cache_write
    assert [(record["reply"], record["usage"]) for record in saved(stub)] == [("tool_use", USAGE[0]._asdict()),
                                                                             ("text", USAGE[1]._asdict())]


def test_each_later_request_of_a_session_gets_its_own_tool_call(stub):
    tools = [{"name": "bash"}]
    done = {"role": "assistant", "content": [{"type": "text", "text": "Done."}]}
    messages = [{"role": "user", "content": "first"}, *call(0), done, {"role": "user", "content": "second"}]
    events = post(stub, {"model": "claude-sonnet-5-5", "messages": messages, "tools": tools})
    assert events[1]["content_block"] == {"type": "tool_use", "id": "toolu_stub2", "name": "bash", "input": {}}
    assert post(stub, {"model": "m", "messages": [*messages, *call(2)], "tools": tools})[1]["content_block"]["type"] == "text"
