import json
import urllib.request

from stub import USAGE, Stub, edit_command


def post(stub: Stub, body: dict) -> list[dict]:
    request = urllib.request.Request(f"http://127.0.0.1:{stub.server_address[1]}/v1/messages",
                                     data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        text = response.read().decode()
    return [json.loads(line.removeprefix("data: ")) for line in text.splitlines() if line.startswith("data: ")]


def test_the_stub_answers_a_request_with_a_tool_call_then_text_and_saves_the_usage_of_each(tmp_path):
    stub = Stub(tmp_path / "capture", "agent", port=0)
    stub.start()
    try:
        request = {"role": "user", "content": "tidy my downloads"}
        tools = [{"name": "bash"}]
        first = post(stub, {"model": "claude-sonnet-5-5", "messages": [request], "tools": tools})
        call = {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_stub0", "name": "bash"}]}
        result = {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_stub0", "content": "ok"}]}
        second = post(stub, {"model": "claude-sonnet-5-5", "messages": [request, call, result], "tools": tools})
    finally:
        stub.shutdown()
        stub.server_close()
    assert [event["type"] for event in first][:2] == ["message_start", "content_block_start"]
    assert first[1]["content_block"]["type"] == "tool_use"
    assert second[1]["content_block"]["type"] == "text"
    assert first[0]["message"]["usage"]["cache_creation_input_tokens"] == USAGE[0].cache_write
    saved = [json.loads(path.read_text()) for path in sorted((tmp_path / "capture").glob("*.json"))]
    assert [(record["reply"], record["usage"]) for record in saved] == [("tool_use", USAGE[0]._asdict()),
                                                                       ("text", USAGE[1]._asdict())]


def test_the_note_after_a_request_is_not_a_request_of_its_own():
    status = "ok\n[palimpsest] context 9,000 / 1,000,000 tokens | file /tmp/pi-palimpsest/s/context.jsonl"
    call = {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_stub0", "name": "bash"}]}
    result = {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_stub0", "content": status}]}
    done = {"role": "assistant", "content": [{"type": "text", "text": "done"}]}
    note = {"role": "user", "content": [{"type": "text", "text": "[palimpsest] Your context file is /tmp/pi-palimpsest/s/"
                                                                "context.jsonl. These are its largest messages"}]}
    messages = [{"role": "user", "content": "first"}, call, result, done, {"role": "user", "content": "second"}]
    assert edit_command({"messages": messages}) == edit_command({"messages": [*messages, note]}) is not None
