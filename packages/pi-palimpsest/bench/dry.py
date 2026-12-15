from __future__ import annotations

import json
import re
import secrets
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import harbor_io
import report
import runs
import suite
from arms import agent_kwargs
from runs import MAX_CONCURRENT
from palimpsest_agent import AGENT_IMPORT, PRICES, PROBE, TOKEN_FILE_ENV
from stub import CONTEXT_FILE, FIRST_CALL, Stub, Usage, fingerprint
from suite import Task
from telltale import hits

# Pi 1.7 declares this with every tool set ("Reserved placeholder. Never available. Never call this.").
PI_PLACEHOLDER = "__pi_deferred_placeholder__"
DRY_TIMEOUT_SEC = 900
# The start of the status line Palimpsest ends the last tool result with, after a turn that ran tools.
STATUS_MARK = "[palimpsest] context"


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


def system_text(body: dict) -> str:
    system = body.get("system")
    if isinstance(system, list):
        return "\n".join(part.get("text", "") for part in system)
    return system or ""


def prompt_chars(body: dict) -> int:
    return len(system_text(body)) + len(json.dumps(body.get("tools")))


def tool_results(body: dict) -> str:
    out = []
    for message in body.get("messages", []):
        for part in message.get("content") if isinstance(message.get("content"), list) else []:
            if part.get("type") == "tool_result":
                content = part.get("content")
                out.append(content if isinstance(content, str) else
                           "\n".join(piece.get("text", "") for piece in content or []))
    return "\n".join(out)


def result_text(body: dict, call: str) -> str | None:
    """The first text block of the tool result that answers this call, in a request."""
    for message in body.get("messages", []):
        for part in message.get("content") if isinstance(message.get("content"), list) else []:
            if part.get("type") == "tool_result" and part.get("tool_use_id") == call:
                content = part.get("content")
                return content if isinstance(content, str) else next(
                    (piece.get("text") for piece in content or [] if piece.get("type") == "text"), "")
    return None


def check_auth(records: list[dict], token: str, failures: list[str]) -> None:
    for record in records:
        auth = record["auth"]
        if auth.get("scheme") != "Bearer" or not auth.get("oauth"):
            failures.append(f"{record['path']}: auth is {auth or 'missing'}, not an OAuth Bearer token")
        elif auth.get("sha256") != fingerprint(token):
            failures.append(f"{record['path']}: Bearer token is not the configured one")
        if "x-api-key" in record["headers"]:
            failures.append(f"{record['path']}: sends x-api-key")


def declared_tools(mcp_servers: list[str]) -> list[str]:
    """The tools every arm's requests declare, lowercased, besides Pi's placeholder. Palimpsest adds none."""
    # Pi 1.7 turns codemode on from mcp.json, before the servers connect, so its scripts can call their tools.
    return ["read", "bash", "edit", "write", *(["codemode"] if mcp_servers else [])]


def check_agent(outcome: Outcome, token: str, model: str, mcp_servers: list[str], arm: dict,
                probe_asked: bool = False, steps: int = 1) -> None:
    """One arm's dry run of a task of this many steps, each a request the stub answers with a tool call then text."""
    failures, records = outcome.failures, requests(outcome.capture)
    if [record["reply"] for record in records] != ["tool_use", "text"] * steps:
        failures.append(f"expected a tool call then an answer, {steps} times, got {[r['reply'] for r in records]}")
    check_auth(records, token, failures)
    for record in records:
        body = record["body"]
        if body.get("model") != model:
            failures.append(f"model {body.get('model')!r}, expected {model!r}")
        names = [tool.get("name") for tool in body.get("tools") or []]
        if [name.lower() for name in names if name != PI_PLACEHOLDER] != (expected := declared_tools(mcp_servers)):
            failures.append(f"declares tools {names}, expected {expected}")
        for label, text in (("system prompt", system_text(body)), ("tools", json.dumps(body.get("tools")))):
            failures += [f"telltale in {label}: ...{hit}..." for hit in hits(text)]
    probe = tool_results(records[-1]["body"]) if records else ""
    if not probe:
        failures.append("no probe output reached the endpoint")
    failures += [f"telltale in probe output: ...{hit}..." for hit in hits(probe)]
    system = system_text(records[0]["body"]) if records else ""
    for server in mcp_servers:
        if f"- mcp__{server} (codemode)" not in system:
            failures.append(f"system prompt does not offer the {server} MCP server through codemode")
        if f"mcp__{server}__" not in probe:
            failures.append(f"the codemode probe's ALL_TOOLS does not list the {server} MCP server's tools")
    palimpsest = "palimpsest" in arm
    answers = [record["body"] for record in records[1::2]]  # each request that carries a tool call's result
    missing = [step for step, body in enumerate(answers, 1) if STATUS_MARK not in tool_results(body)]
    if palimpsest and (missing or not answers):
        failures.append(f"the request after the tool call has no {STATUS_MARK!r} line in a tool result"
                        + (f" (steps {missing})" if steps > 1 else ""))
    if not palimpsest and any(STATUS_MARK in json.dumps(record["body"].get("messages")) for record in records):
        failures.append(f"a stock arm's request carries a {STATUS_MARK!r} line")
    if palimpsest and steps > 1 and records:
        # Pi restarts for each step. The session, and so the context file, must carry over, and an edit must apply.
        if len(files := set(CONTEXT_FILE.findall(probe))) != 1:
            failures.append(f"the status lines name {len(files)} context files, expected one across the steps")
        # The status line is a session message of its own, so it still ends the removed result's turn.
        first = result_text(records[-1]["body"], FIRST_CALL)
        if first is None or first.partition(STATUS_MARK)[0].rstrip() != "[result removed]":
            failures.append(f"the edit at the second step did not apply: the first probe's result reads {first!r}")
    if records and probe_asked != (PROBE in json.dumps(records[0]["body"].get("messages"))):
        failures.append(f"the handoff request is {'missing from' if probe_asked else 'in'} the first message")
    for marker in ("pi-mcp-adapter", "PI_CODING_AGENT_DIR"):
        if marker in probe:
            failures.append(f"probe output shows {marker}")
    outcome.notes.append(f"probe output: {len(probe.splitlines())} lines")
    if records:
        outcome.notes.append(f"tools declared: {[tool.get('name') for tool in records[0]['body'].get('tools') or []]}")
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
    if unlogged := [directory.relative_to(trials[0]).as_posix() for directory in harbor_io.agent_dirs(trials[0], result)
                    if not (directory / "pi.txt").is_file()]:
        failures.append(f"no pi.txt in {unlogged}")
    seen = runs.evidence(trials[0])
    if not seen.agent_started or seen.agent_errors or seen.stderr:
        failures.append(f"the supervisor reads the run as started={seen.agent_started}, Pi errors "
                        f"{list(seen.agent_errors)}, other output {list(seen.stderr)[:3]}")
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
        "edits": int(palimpsest and steps > 1),
        "undos": 0,
        "request_errors": [],
        "probe": "missing" if probe_asked else None,  # the stub writes no handoff note
    }
    for key, value in want.items():
        if got[key] != value:
            failures.append(f"report {key}={got[key]!r}, expected {value!r}")
    cost = sum(u.input * prices[0] + u.output * prices[1] + u.cache_read * prices[2] + u.cache_write * prices[3]
               for u in used) / 1e6
    if abs((got["cost_usd"] or 0) - cost) > 1e-9:
        failures.append(f"report cost_usd={got['cost_usd']}, expected {cost}")
    outcome.notes.append(f"report: ${got['cost_usd']}, {got['turns']} turns, peak prompt {got['peak_prompt_tokens']}, "
                         f"{got['edits']} edits, settings {got['settings']}")


def run_agent(task: Task, name: str, arm: dict, model: str, root: Path, token_file: Path, token: str) -> Outcome:
    spec = arm.get("palimpsest") or f"pi-{arm['pi']}"
    label = re.sub(r"[^A-Za-z0-9_.-]+", "-", f"{spec}-{task.source}-{task.name}")
    capture = root / "capture" / label
    stub = Stub(capture, "agent")
    stub.start()
    try:
        job = f"dry-{label}"
        config = {
            "job_name": job,
            "jobs_dir": root.as_posix(),
            "n_concurrent_trials": 1,
            "agents": [{
                "import_path": AGENT_IMPORT,
                "model_name": f"anthropic/{model}",
                "kwargs": {**agent_kwargs(arm), "endpoint": f"http://host.docker.internal:{stub.server_address[1]}",
                           **({"probe": True} if suite.probes(task.source) else {})},
                "override_timeout_sec": DRY_TIMEOUT_SEC,
                "max_timeout_sec": DRY_TIMEOUT_SEC,
                **({"resume_trajectory": True} if suite.resumes(task.source) else {}),
            }],
            "verifier": {"disable": True},
            **suite.harbor_target(task),
        }
        harbor_io.run_job(config, root / f"{job}.json", env={TOKEN_FILE_ENV: str(token_file)})
    finally:
        stub.shutdown()
        stub.server_close()
    outcome = Outcome(label, root / job, capture, task=task, arm=name)
    trials = harbor_io.trial_dirs(outcome.job_dir)
    directory = harbor_io.task_dir(task, harbor_io.trial_task_digest(trials[0]) if trials else None)
    task_toml = tomllib.loads((directory / "task.toml").read_text(encoding="utf-8")) if directory else {}
    servers = [server["name"] for server in task_toml.get("environment", {}).get("mcp_servers", [])]
    check_agent(outcome, token, model, servers, arm, suite.probes(task.source), task.steps)
    return outcome


def run_judge(task: Task, model: str, root: Path, token: str) -> Outcome:
    capture = root / "capture" / "judge"
    stub = Stub(capture, "judge")
    stub.start()
    name = "dry-judge"
    try:
        config = {
            "job_name": name,
            "jobs_dir": root.as_posix(),
            "n_concurrent_trials": 1,
            "agents": [{"name": "oracle"}],
            **suite.harbor_target(task),
        }
        harbor_io.run_job(config, root / f"{name}.json", env={
            "AGENT_JUDGE_API_URL": f"http://host.docker.internal:{stub.server_address[1]}",
            "AGENT_JUDGE_MODEL": model,
            "AGENT_JUDGE_API_KEY": token,
        })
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
        outcome.notes.append(f"judge settings: pi {settings.get('pi_version')}, api {settings.get('api')}, "
                             f"model {settings.get('model')}, thinking {settings.get('thinking')}")
    for path in outcome.job_dir.rglob("*"):
        if path.is_file() and token.encode() in path.read_bytes():
            outcome.failures.append(f"token found in {path}")
    outcome.notes.append(f"{len(records)} judge requests")
    return outcome


def run(tasks: list[Task], arms: dict[str, dict], model: str, root: Path, judge_task: Task | None,
        judge_model: str, concurrent: int = MAX_CONCURRENT) -> list[Outcome]:
    """Each arm, a plan["arms"] entry by name, on each task."""
    token = fake_token()
    token_file = write_token(root / "token", token)
    jobs = [(task, name, arm) for task in tasks for name, arm in arms.items()]
    with ThreadPoolExecutor(max_workers=concurrent) as pool:
        futures = [pool.submit(run_agent, task, name, arm, model, root, token_file, token) for task, name, arm in jobs]
        outcomes = [future.result() for future in futures]
    if judge_task is not None:
        outcomes.append(run_judge(judge_task, judge_model, root, token))
    return outcomes
