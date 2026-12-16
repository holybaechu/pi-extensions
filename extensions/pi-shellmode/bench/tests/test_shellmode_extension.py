import json
import urllib.request

import pytest

from pi_bench import dry
from pi_bench import extension
from pi_bench.extension import DryRun
from pi_shellmode import EXTENSION, LIST_COMMANDS
from pi_bench.stub import Stub

ARM = {"extension": "pi-shellmode", "ref": "main", "commit": "0" * 40, "package": "x.tar"}
STOCK = {"pi": "default", "settings": {}}


def test_the_bench_loads_shellmode_s_package_by_its_name():
    package = extension.load("pi-shellmode")
    assert package.name == "pi-shellmode" and package.bench.name == "bench"
    assert package.extension.tools == EXTENSION.tools == ("bash",)
    assert "swe-rebench" in package.suite["sources"]
    assert "pi-shellmode" in extension.names()


def captured(tmp_path, tools: list[str]) -> dry.Outcome:
    capture = tmp_path / "capture"
    capture.mkdir()
    for number, reply in enumerate(("tool_use", "text"), start=1):
        body = {
            "model": "m",
            "system": "",
            "messages": [],
            "tools": [{"name": name, "input_schema": {}} for name in tools],
        }
        record = {"path": "/v1/messages", "headers": {}, "auth": {}, "body": body, "reply": reply}
        (capture / f"{number:04d}.json").write_text(json.dumps(record), encoding="utf-8")
    return dry.Outcome("x", tmp_path / "job", capture)


@pytest.mark.parametrize(
    "tools, failures",
    [
        (["bash"], []),
        (["read", "bash", "edit", "write"], ["declares tools ['read', 'bash', 'edit', 'write'], expected ['bash']"]),
        (["bash", "mcp__zapier__find"], ["declares MCP tools ['mcp__zapier__find'], expected none of them"]),
    ],
)
def test_shellmode_s_arm_declares_bash_alone_and_no_mcp_tool(tmp_path, tools, failures):
    outcome = captured(tmp_path, tools)
    dry.check_agent(outcome, "t", "m", ["zapier"], ARM, EXTENSION)
    assert sorted({line for line in outcome.failures if line.startswith("declares")}) == failures


def run(arm: dict, probe: str) -> DryRun:
    return DryRun(arm, records=[], probe=probe, steps=1, mcp_servers=["zapier", "github"], measured={})


def test_shellmode_s_arm_lists_each_task_mcp_server_among_its_commands():
    assert EXTENSION.dry_failures(run(ARM, "zapier__find  github__issue")) == []
    assert EXTENSION.dry_failures(run(ARM, "zapier__find")) == [
        "probe output does not list the github MCP server's tools"
    ]


def test_a_stock_arm_reaches_mcp_through_codemode_so_shellmode_checks_nothing_on_it():
    assert EXTENSION.dry_failures(run(STOCK, "")) == []


def test_the_stub_s_probe_lists_shellmode_s_commands(tmp_path):
    stub = Stub(tmp_path / "capture", "agent", command=EXTENSION.stub_command)
    stub.start()
    try:
        body = {"model": "m", "messages": [{"role": "user", "content": "go"}], "tools": [{"name": "bash"}]}
        request = urllib.request.Request(
            f"http://127.0.0.1:{stub.server_address[1]}/v1/messages",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            text = response.read().decode()
    finally:
        stub.shutdown()
        stub.server_close()
    delta = next(
        json.loads(line.removeprefix("data: "))["delta"]
        for line in text.splitlines()
        if line.startswith("data: ") and "input_json_delta" in line
    )
    command = json.loads(delta["partial_json"])["command"]
    assert LIST_COMMANDS in command and command.endswith("python3 --version; jq --version")
