from __future__ import annotations

import json
import re
import secrets
import socket
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from pi_bench import harbor_io
from pi_bench import report
from pi_bench import runs
from pi_bench import suite
from pi_bench.arms import agent_kwargs
from pi_bench.extension import DryRun, Extension, Package
from pi_bench.runs import MAX_CONCURRENT
from pi_bench.pi_agent import AGENT_IMPORT, HANDOFF_REQUEST, PRICES, TOKEN_FILE_ENV
from pi_bench.stub import CODEMODE_NAMESPACE, Stub, Usage, codemode_section, fingerprint, system_text
from pi_bench.suite import Task
from pi_bench.telltale import hits

# Pi 1.10 declares this with every tool set ("Reserved placeholder. Never available. Never call this.").
PI_PLACEHOLDER = "__pi_deferred_placeholder__"
DRY_TIMEOUT_SEC = 900


def host_url(port: int) -> str:
    """The stub's URL from inside a task container. Docker Engine on Linux has no host.docker.internal, as Docker
    Desktop has; its default bridge's gateway is the host on every network the containers join. Rootless Docker's
    bridge lives in rootlesskit's own network namespace, so its gateway is not the host, and the host's loopback is cut
    off by default: there the host's address on its default route reaches it."""

    def docker(*args: str) -> str:
        return subprocess.run(["docker", *args], check=True, capture_output=True, text=True).stdout.strip()

    host = "host.docker.internal"
    if sys.platform == "linux" and "Docker Desktop" not in docker("info", "-f", "{{.OperatingSystem}}"):
        if "rootless" in docker("info", "-f", "{{.SecurityOptions}}"):
            host = outbound_address()
        else:
            host = docker("network", "inspect", "bridge", "-f", "{{(index .IPAM.Config 0).Gateway}}")
    return f"http://{host}:{port}"


def outbound_address() -> str:
    """The host's address on its default route. Connecting a UDP socket sends nothing; it only picks the route."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("192.0.2.1", 9))  # TEST-NET-1: never routed anywhere, so no packet could matter
        return probe.getsockname()[0]


def fake_token() -> str:
    return "sk-ant-oat01-dry" + secrets.token_hex(24)


def write_token(path: Path, token: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token, encoding="utf-8")
    return path


@dataclass
class Outcome:
    name: str
    job_dir: Path
    capture: Path
    failures: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    task: Task | None = None
    arm: str | None = None
    prompt_chars: int | None = None


def requests(capture: Path) -> list[dict]:
    records = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(capture.glob("*.json"))]
    return [record for record in records if record["reply"] != "404"]


def prompt_chars(body: dict) -> int:
    return len(system_text(body)) + len(json.dumps(body.get("tools")))


def tool_results(body: dict) -> str:
    out = []
    for message in body.get("messages", []):
        for part in message.get("content") if isinstance(message.get("content"), list) else []:
            if part.get("type") == "tool_result":
                content = part.get("content")
                out.append(
                    content if isinstance(content, str) else "\n".join(piece.get("text", "") for piece in content or [])
                )
    return "\n".join(out)


def check_auth(records: list[dict], token: str, failures: list[str]) -> None:
    for record in records:
        auth = record["auth"]
        if auth.get("scheme") != "Bearer" or not auth.get("oauth"):
            failures.append(f"{record['path']}: auth is {auth or 'missing'}, not an OAuth Bearer token")
        elif auth.get("sha256") != fingerprint(token):
            failures.append(f"{record['path']}: Bearer token is not the configured one")
        if "x-api-key" in record["headers"]:
            failures.append(f"{record['path']}: sends x-api-key")


def mcp_reach(arm: dict, extension: Extension) -> str:
    """How an arm's model reaches the task's MCP tools: the extension's own way when it replaces Pi's tools, codemode
    scripts, or direct calls."""
    if "pi" not in arm:
        return "codemode" if extension.tools is None else "extension"
    return arm.get("exposure") or "codemode"


def declared_tools(arm: dict, mcp_servers: list[str], extension: Extension) -> list[str]:
    """The tools an arm's requests declare, lowercased, besides Pi's placeholder and MCP tools."""
    reach = mcp_reach(arm, extension)
    if reach == "extension":
        return list(extension.tools)
    if arm.get("pi") == "codemode":
        return ["codemode"]
    # Pi 1.10 turns codemode on from mcp.json, before the servers connect, so its scripts can call their tools.
    return ["read", "bash", "edit", "write", *(["codemode"] if mcp_servers and reach == "codemode" else [])]


def required_share(tools: list[dict]) -> str:
    """How many of the declared MCP tools' parameters their schemas mark required."""
    schemas = [tool.get("input_schema") or {} for tool in tools]
    required = sum(len(schema.get("required") or []) for schema in schemas)
    return f"{required} of {sum(len(schema.get('properties') or {}) for schema in schemas)} parameters required"


# The tools every arm's container gets, with the first line each prints for --version.
TOOL_VERSIONS = (("python3", r"^Python 3\.\d+\.\d+\S*\r?$"), ("jq", r"^jq-\d+\.\d+\S*\r?$"))


def missing_tools(probe: str) -> list[str]:
    """The tools of TOOL_VERSIONS whose --version line the probe output lacks."""
    return [tool for tool, version in TOOL_VERSIONS if not re.search(version, probe, re.MULTILINE)]


def check_agent(
    outcome: Outcome,
    token: str,
    model: str,
    mcp_servers: list[str],
    arm: dict,
    extension: Extension,
    steps: int = 1,
    handoff_asked: bool = False,
) -> None:
    """One arm's dry run of a task of this many steps, each a request the stub answers with a tool call then text.
    The extension's own checks run once the trial is read."""
    failures, records = outcome.failures, requests(outcome.capture)
    if [record["reply"] for record in records] != ["tool_use", "text"] * steps:
        failures.append(f"expected a tool call then an answer, {steps} times, got {[r['reply'] for r in records]}")
    check_auth(records, token, failures)
    reach = mcp_reach(arm, extension)
    for record in records:
        body = record["body"]
        if body.get("model") != model:
            failures.append(f"model {body.get('model')!r}, expected {model!r}")
        names = [tool.get("name") for tool in body.get("tools") or []]
        mcp = [name for name in names if name.startswith("mcp__")]
        if [name.lower() for name in names if name not in (PI_PLACEHOLDER, *mcp)] != (
            expected := declared_tools(arm, mcp_servers, extension)
        ):
            failures.append(f"declares tools {names}, expected {expected}")
        unexpected = [
            name
            for name in mcp
            if reach != "direct" or not any(name.startswith(f"mcp__{server}__") for server in mcp_servers)
        ]
        if unexpected:
            failures.append(f"declares MCP tools {unexpected}, expected none of them")
        for server in mcp_servers if reach == "direct" else []:
            if not any(name.startswith(f"mcp__{server}__") for name in mcp):
                failures.append(f"declares none of the {server} MCP server's tools")
        for label, text in (("system prompt", system_text(body)), ("tools", json.dumps(body.get("tools")))):
            failures += [f"telltale in {label}: ...{hit}..." for hit in hits(text)]
    probe = tool_results(records[-1]["body"]) if records else ""
    if not probe:
        failures.append("no probe output reached the endpoint")
    failures += [f"telltale in probe output: ...{hit}..." for hit in hits(probe)]
    system = system_text(records[0]["body"]) if records else ""
    for server in mcp_servers:
        if reach == "codemode" and f"mcp__{server}" not in CODEMODE_NAMESPACE.findall(codemode_section(system)):
            failures.append(f"system prompt does not offer the {server} MCP server through codemode")
        if reach == "codemode" and f"mcp__{server}__" not in probe:
            failures.append(f"the codemode probe's ALL_TOOLS does not list the {server} MCP server's tools")
    if probe:
        failures += [f"probe output shows no {tool} --version" for tool in missing_tools(probe)]
    if records and handoff_asked != (HANDOFF_REQUEST in json.dumps(records[0]["body"].get("messages"))):
        failures.append(f"the handoff request is {'missing from' if handoff_asked else 'in'} the first message")
    for marker in ("pi-mcp-adapter", "PI_CODING_AGENT_DIR"):
        if marker in probe:
            failures.append(f"probe output shows {marker}")
    outcome.notes.append(f"probe output: {len(probe.splitlines())} lines")
    if records:
        tools = records[0]["body"].get("tools") or []
        outcome.notes.append(f"tools declared: {[tool.get('name') for tool in tools]}")
        if mcp := [tool for tool in tools if tool.get("name", "").startswith("mcp__")]:
            outcome.notes.append(f"{len(mcp)} MCP tools declared, {required_share(mcp)}")
        outcome.prompt_chars = prompt_chars(records[0]["body"])

    for path in [*outcome.job_dir.rglob("*"), *outcome.capture.rglob("*")]:
        if path.is_file() and token.encode() in path.read_bytes():
            failures.append(f"token found in {path}")

    trials = harbor_io.trial_dirs(outcome.job_dir)
    result = harbor_io.read_json(trials[0] / "result.json") if trials else None
    if not result:
        failures.append("no trial result.json")
        return
    if error := harbor_io.exception_info(result):
        failures.append(f"trial error {error.get('exception_type')}: {str(error.get('exception_message'))[:300]}")
    # Each step writes its own pi.txt; the supervisor reads the last one with the session every step continued.
    if unlogged := [
        directory.relative_to(trials[0]).as_posix()
        for directory in harbor_io.agent_dirs(trials[0], result)
        if not (directory / "pi.txt").is_file()
    ]:
        failures.append(f"no pi.txt in {unlogged}")
    seen = runs.evidence(trials[0])
    if not seen.agent_started or seen.agent_errors or seen.stderr:
        failures.append(
            f"the supervisor reads the run as started={seen.agent_started}, Pi errors "
            f"{list(seen.agent_errors)}, other output {list(seen.stderr)[:3]}"
        )
    # What the report reads from the trial against what the stub answered, so each request counts once.
    got = report.measured(trials[0], result)
    used = [Usage(**record["usage"]) for record in records]
    prices = PRICES[model]
    want = {
        "input_tokens": sum(u.input for u in used),
        "cache_read_tokens": sum(u.cache_read for u in used),
        "cache_write_tokens": sum(u.cache_write for u in used),
        "output_tokens": sum(u.output for u in used),
        "turns": len(records),
        "peak_prompt_tokens": max((u.input + u.cache_read + u.cache_write for u in used), default=None),
        "undos": 0,
        "request_errors": [],
        "handoff": "missing" if handoff_asked else None,  # the stub writes no handoff note
    }
    if "pi" in arm:
        want["edits"] = 0  # an extension's arm leaves its own edits to its checks
    for key, value in want.items():
        if got[key] != value:
            failures.append(f"report {key}={got[key]!r}, expected {value!r}")
    failures += extension.dry_failures(DryRun(arm, records, probe, steps, mcp_servers, got))
    cost = (
        sum(
            u.input * prices[0] + u.output * prices[1] + u.cache_read * prices[2] + u.cache_write * prices[3]
            for u in used
        )
        / 1e6
    )
    if abs((got["cost_usd"] or 0) - cost) > 1e-9:
        failures.append(f"report cost_usd={got['cost_usd']}, expected {cost}")
    outcome.notes.append(
        f"report: ${got['cost_usd']}, {got['turns']} turns, peak prompt {got['peak_prompt_tokens']}, "
        f"{got['edits']} edits, settings {got['settings']}"
    )


def run_agent(
    task: Task, name: str, arm: dict, pkg: Package, model: str, root: Path, token_file: Path, token: str
) -> Outcome:
    spec = arm.get("ref") or f"pi-{arm['pi']}"
    label = re.sub(r"[^A-Za-z0-9_.-]+", "-", f"{spec}-{task.source}-{task.name}")
    capture = root / "capture" / label
    stub = Stub(capture, "agent", command=pkg.extension.stub_command)
    stub.start()
    try:
        job = f"dry-{label}"
        config = {
            "job_name": job,
            "jobs_dir": root.as_posix(),
            "n_concurrent_trials": 1,
            "agents": [
                {
                    "import_path": AGENT_IMPORT,
                    "model_name": f"anthropic/{model}",
                    "kwargs": {
                        **agent_kwargs(arm),
                        "endpoint": host_url(stub.server_address[1]),
                        **({"handoff": True} if suite.handoffs(task.source, pkg.suite) else {}),
                    },
                    "override_timeout_sec": DRY_TIMEOUT_SEC,
                    "max_timeout_sec": DRY_TIMEOUT_SEC,
                    **({"resume_trajectory": True} if suite.resumes(task.source, pkg.suite) else {}),
                }
            ],
            "verifier": {"disable": True},
            **suite.harbor_target(task, pkg.suite),
        }
        harbor_io.run_job(config, root / f"{job}.json", env={TOKEN_FILE_ENV: str(token_file)})
    finally:
        stub.shutdown()
        stub.server_close()
    outcome = Outcome(label, root / job, capture, task=task, arm=name)
    trials = harbor_io.trial_dirs(outcome.job_dir)
    directory = harbor_io.task_dir(task, pkg.suite, harbor_io.trial_task_digest(trials[0]) if trials else None)
    task_toml = tomllib.loads((directory / "task.toml").read_text(encoding="utf-8")) if directory else {}
    servers = [server["name"] for server in task_toml.get("environment", {}).get("mcp_servers", [])]
    check_agent(outcome, token, model, servers, arm, pkg.extension, task.steps, suite.handoffs(task.source, pkg.suite))
    return outcome


def run_judge(task: Task, config: dict, model: str, root: Path, token: str) -> Outcome:
    capture = root / "capture" / "judge"
    stub = Stub(capture, "judge")
    stub.start()
    name = "dry-judge"
    try:
        job = {
            "job_name": name,
            "jobs_dir": root.as_posix(),
            "n_concurrent_trials": 1,
            "agents": [{"name": "oracle"}],
            **suite.harbor_target(task, config),
        }
        harbor_io.run_job(
            job,
            root / f"{name}.json",
            env={
                "AGENT_JUDGE_API_URL": host_url(stub.server_address[1]),
                "AGENT_JUDGE_MODEL": model,
                "AGENT_JUDGE_API_KEY": token,
            },
        )
    finally:
        stub.shutdown()
        stub.server_close()
    outcome = Outcome("judge", root / name, capture)
    records = requests(capture)
    if not records:
        outcome.failures.append("no judge request reached the stub")
    check_auth(records, token, outcome.failures)
    models = {record["body"].get("model") for record in records}
    if records and models != {model}:
        outcome.failures.append(f"judge models {models}, expected {model}")
    trials = harbor_io.trial_dirs(outcome.job_dir)
    usage_path = trials[0] / "verifier" / "judge" / "judge-usage.json" if trials else None
    usage = harbor_io.read_json(usage_path) if usage_path else None
    if not usage:
        outcome.failures.append("no verifier/judge/judge-usage.json")
    else:
        outcome.notes.append(f"judge usage {usage}")
    settings = harbor_io.read_json(trials[0] / "verifier" / "judge-settings.json") if trials else None
    if settings:
        outcome.notes.append(
            f"judge settings: pi {settings.get('pi_version')}, api {settings.get('api')}, "
            f"model {settings.get('model')}, thinking {settings.get('thinking')}"
        )
    for path in outcome.job_dir.rglob("*"):
        if path.is_file() and token.encode() in path.read_bytes():
            outcome.failures.append(f"token found in {path}")
    outcome.notes.append(f"{len(records)} judge requests")
    return outcome


def run(
    tasks: list[Task],
    arms: dict[str, dict],
    pkg: Package,
    model: str,
    root: Path,
    judge_task: Task | None,
    judge_model: str,
    concurrent: int = MAX_CONCURRENT,
) -> list[Outcome]:
    """Each arm, a plan["arms"] entry by name, on each task."""
    token = fake_token()
    token_file = write_token(root / "token", token)
    jobs = [(task, name, arm) for task in tasks for name, arm in arms.items()]
    with ThreadPoolExecutor(max_workers=concurrent) as pool:
        futures = [
            pool.submit(run_agent, task, name, arm, pkg, model, root, token_file, token) for task, name, arm in jobs
        ]
        outcomes = [future.result() for future in futures]
    if judge_task is not None:
        outcomes.append(run_judge(judge_task, pkg.suite, judge_model, root, token))
    return outcomes
