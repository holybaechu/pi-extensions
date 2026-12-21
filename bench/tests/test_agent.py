import asyncio
import json
import shutil
from pathlib import Path

import pytest
from harbor.agents.installed.base import NonZeroAgentExitCodeError
from harbor.agents.installed.pi import Pi
from harbor.models.agent.context import AgentContext
from harbor.models.task.config import MCPServerConfig

from pi_bench import cli, pi_agent
from pi_bench.arms import agent_kwargs
from pi_bench.pi_agent import HANDOFF, HANDOFF_REQUEST, PRICES, TOKEN_FILE_ENV, PiRunError, ExtensionPi, grade_handoff
from pi_bench.telltale import hits

ARM = {"extension": "pi-shellmode", "ref": "main", "package": "x.tar"}
RATE_LIMITED = '429 {"type":"error","error":{"type":"rate_limit_error","message":"rate limited"}}'


class Container:
    """Pi's logs stay in the container until Harbor copies them to the host, after run() returns."""

    default_user = None

    def __init__(self, root):
        self.root = root
        self.calls = []

    async def exec(self, command, user=None, env=None, cwd=None, timeout_sec=None):
        self.calls.append((command, env or {}))
        return type("Result", (), {"return_code": 0, "stdout": "/root", "stderr": ""})()

    def path(self, inside: str):
        return self.root / inside.lstrip("/")

    async def download_file(self, source_path, target_path) -> None:
        shutil.copyfile(self.path(str(source_path)), target_path)


def run_pi(tmp_path, monkeypatch, *messages: dict, handoff: bool = False) -> tuple[ExtensionPi, Container, list[str]]:
    container = Container(tmp_path / "container")
    instructions = []

    async def pi_exits_cleanly(self, instruction, environment, context):
        instructions.append(instruction)
        log = container.path((self.environment_logs_dir / self._OUTPUT_FILENAME).as_posix())
        log.parent.mkdir(parents=True)
        log.write_text("\n".join(json.dumps({"type": "message_end", "message": m}) for m in messages))

    monkeypatch.setattr(Pi, "run", pi_exits_cleanly)
    agent = ExtensionPi(logs_dir=tmp_path / "host", model_name="anthropic/claude-sonnet-5-5", **ARM, handoff=handoff)
    asyncio.run(agent.run("do it", container, AgentContext()))
    return agent, container, instructions


def test_a_run_that_ended_in_an_api_error_fails_the_agent(tmp_path, monkeypatch):
    with pytest.raises(PiRunError, match="rate_limit_error"):
        run_pi(
            tmp_path,
            monkeypatch,
            {"role": "assistant", "stopReason": "stop"},
            {"role": "assistant", "stopReason": "error", "errorMessage": RATE_LIMITED},
        )


def test_a_run_that_finished_passes(tmp_path, monkeypatch):
    run_pi(
        tmp_path,
        monkeypatch,
        {"role": "assistant", "stopReason": "error", "errorMessage": RATE_LIMITED},
        {"role": "assistant", "stopReason": "stop"},
    )


@pytest.mark.parametrize(
    "note, grade",
    [
        (None, "missing"),
        ("status: done\nadded the parser\n", "ok"),
        ("  status: blocked  \r\nno data file\n", "ok"),
        ("status: done\n\nadded the parser\n", "malformed"),
        ("status: done\n", "malformed"),
        ("Status: Done\nadded the parser\n", "malformed"),
        ("status: finished\nadded the parser\n", "malformed"),
        ("", "malformed"),
    ],
)
def test_the_handoff_note_is_graded_on_its_first_two_lines(note, grade):
    assert grade_handoff(note) == grade


def test_the_handoff_request_says_nothing_that_tells_the_model_it_is_measured():
    assert hits(HANDOFF_REQUEST) == []


@pytest.mark.parametrize("note, grade", [("status: done\nadded the parser\n", "ok"), (None, "missing")])
def test_a_run_asked_for_the_handoff_note_asks_first_and_grades_the_copy_harbor_brings_back(
    tmp_path, monkeypatch, note, grade
):
    agent, container, instructions = run_pi(
        tmp_path, monkeypatch, {"role": "assistant", "stopReason": "stop"}, handoff=True
    )
    assert instructions == [f"{HANDOFF_REQUEST}\n\ndo it"]
    copies = [command for command, _ in container.calls if f"cp ~/{HANDOFF} " in command]
    assert len(copies) == 1 and copies[0].endswith(f"; cp ~/{HANDOFF} /logs/agent/{HANDOFF} 2>/dev/null || true")
    if note is not None:
        (tmp_path / "host").mkdir(exist_ok=True)
        (tmp_path / "host" / HANDOFF).write_text(note, encoding="utf-8")
    context = AgentContext()
    agent.populate_context_post_run(context)
    assert context.metadata["handoff"] == grade
    assert context.metadata["settings"]["handoff"] is True


def test_a_run_not_asked_for_the_note_keeps_the_instruction_and_has_no_handoff_grade(tmp_path, monkeypatch):
    agent, container, instructions = run_pi(tmp_path, monkeypatch, {"role": "assistant", "stopReason": "stop"})
    assert instructions == ["do it"]
    assert not [command for command, _ in container.calls if HANDOFF in command]
    context = AgentContext()
    agent.populate_context_post_run(context)
    assert "handoff" not in context.metadata


def test_a_run_that_failed_before_copying_the_note_has_no_handoff_grade(tmp_path, monkeypatch):
    async def pi_times_out(self, instruction, environment, context):
        raise TimeoutError

    monkeypatch.setattr(Pi, "run", pi_times_out)
    agent = ExtensionPi(logs_dir=tmp_path, model_name="anthropic/claude-sonnet-5-5", **ARM, handoff=True)
    with pytest.raises(TimeoutError):
        asyncio.run(agent.run("do it", Container(tmp_path / "container"), AgentContext()))
    context = AgentContext()
    agent.populate_context_post_run(context)
    assert "handoff" not in context.metadata


def usage(cost: float, cache_read: int, cache_write: int) -> dict:
    return {
        "input": 2,
        "output": 1,
        "cacheRead": cache_read,
        "cacheWrite": cache_write,
        "totalTokens": 3 + cache_read + cache_write,
        "cost": {"total": cost},
    }


def test_a_run_costs_the_cache_warming_pi_logs_beside_its_messages(tmp_path):
    agent = ExtensionPi(logs_dir=tmp_path, model_name="anthropic/claude-opus-5-5", **ARM)
    session = tmp_path / agent._SESSIONS_DIRECTORY / "session.jsonl"
    session.parent.mkdir(parents=True)
    entries = [
        {"type": "session", "version": 3, "id": "s", "timestamp": "2026-12-10T00:00:00.000Z", "cwd": "/app"},
        {
            "type": "message",
            "id": "u",
            "parentId": None,
            "timestamp": "2026-12-10T00:00:01.000Z",
            "message": {"role": "user", "content": [{"type": "text", "text": "do it"}], "timestamp": 1},
        },
        {
            "type": "message",
            "id": "a",
            "parentId": "u",
            "timestamp": "2026-12-10T00:00:02.000Z",
            "message": {
                "role": "assistant",
                "content": [{"type": "text", "text": "done"}],
                "stopReason": "stop",
                "usage": usage(0.25, 0, 1000),
                "timestamp": 2,
            },
        },
        # Pi warmed the cache while a tool ran: a billed call that is no message.
        {
            "type": "usage",
            "id": "w",
            "parentId": "a",
            "timestamp": "2026-12-10T00:05:00.000Z",
            "kind": "cache_warm",
            "provider": "anthropic",
            "model": "claude-opus-5-5",
            "usage": usage(0.0125, 60000, 7),
        },
    ]
    session.write_text("\n".join(json.dumps(entry) for entry in entries) + "\n")

    context = AgentContext()
    agent.populate_context_post_run(context)

    assert context.cost_usd == pytest.approx(0.2625)
    assert context.n_cache_tokens == 60000
    assert context.n_output_tokens == 2
    assert context.metadata["cache_write_tokens"] == 1007
    assert context.metadata["turns"] == 1


class Shell:
    def __init__(self):
        self.calls = []

    async def exec(self, command, user=None, env=None, cwd=None, timeout_sec=None):
        self.calls.append((command, env or {}))
        return type("Result", (), {"return_code": 0, "stdout": "/root", "stderr": ""})()


def test_a_resumed_step_counts_only_its_own_turns_and_cache_writes_as_harbor_counts_its_cost(tmp_path, monkeypatch):
    container = Container(tmp_path / "container")
    session = tmp_path / "host" / "pi" / "sessions" / "s.jsonl"

    def reply(cache_write: int) -> str:
        message = {
            "role": "assistant",
            "stopReason": "stop",
            "usage": {"input": 10, "output": 5, "cacheRead": 0, "cacheWrite": cache_write, "cost": {"total": 0.01}},
        }
        return json.dumps({"type": "message", "message": message}) + "\n"

    async def pi_appends_to_the_session(self, instruction, environment, context):
        # Harbor's Pi notes how far each session file reached before a resumed run, then Pi appends to it.
        lines = session.read_text().count("\n") if session.is_file() else 0
        self._session_usage_start = {session.name: lines} if self._resume else {}
        session.parent.mkdir(parents=True, exist_ok=True)
        with session.open("a") as log:
            log.write(reply(100) + reply(200) if not self._resume else reply(1_000))
        out = container.path((self.environment_logs_dir / self._OUTPUT_FILENAME).as_posix())
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"type": "message_end", "message": {"role": "assistant", "stopReason": "stop"}}))

    monkeypatch.setattr(Pi, "run", pi_appends_to_the_session)
    agent = ExtensionPi(logs_dir=tmp_path / "host", model_name="anthropic/claude-sonnet-5-5", **ARM)
    steps = []
    for start in (agent.run, agent.resume):
        context = AgentContext()
        asyncio.run(start("do it", container, context))
        agent.populate_context_post_run(context)
        steps.append((context.metadata["turns"], context.metadata["cache_write_tokens"], round(context.cost_usd, 2)))
    assert steps == [(2, 300, 0.02), (1, 1_000, 0.01)]


def test_nvm_installs_under_home_even_when_the_image_sets_xdg_config_home(tmp_path):
    # nvm's installer uses $XDG_CONFIG_HOME/nvm when that is non-empty; Harbor's Pi loads ~/.nvm/nvm.sh.
    shell = Shell()
    agent = ExtensionPi(logs_dir=tmp_path, model_name="anthropic/claude-sonnet-5-5", **ARM)
    asyncio.run(agent.install(shell))
    nvm = [env for command, env in shell.calls if "nvm-sh/nvm" in command]
    assert nvm == [{"XDG_CONFIG_HOME": ""}]
    asyncio.run(agent.exec_as_agent(shell, "pi -p hi"))
    assert shell.calls[-1][1] == {}


class BareImage(Shell):
    """An image with only its package manager: a `command -v` check passes only for what its manager installed."""

    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.installed = set()

    async def exec(self, command, user=None, env=None, cwd=None, timeout_sec=None):
        await super().exec(command, user, env)
        found = self.manager if "for manager in" in command else ""
        if " install -y " in command or " add --no-cache " in command:
            self.installed.update(command.split())
        missing = command.startswith("command -v") and command.split()[2] not in self.installed
        return type("Result", (), {"return_code": 1 if missing else 0, "stdout": found, "stderr": ""})()


@pytest.mark.parametrize("manager, install", [("apt-get", "apt-get install -y"), ("apk", "apk add --no-cache")])
@pytest.mark.parametrize("arm", [ARM, {"pi": "default"}])
def test_every_arm_installs_python3_and_jq_when_the_image_lacks_them(tmp_path, manager, install, arm):
    shell = BareImage(manager)
    agent = ExtensionPi(logs_dir=tmp_path, model_name="anthropic/claude-sonnet-5-5", **arm)
    asyncio.run(agent.install(shell))
    installs = [command.split(install)[1].split() for command, _ in shell.calls if install in command]
    assert any({"python3", "jq"} <= set(packages) for packages in installs)
    # One index update, not a second one for Pi's curl.
    assert sum("update" in command for command, _ in shell.calls if manager in command) <= 1


class UnknownManagerImage(BareImage):
    """No package manager Harbor knows, so nothing installs, and the tools do not run."""

    def __init__(self):
        super().__init__("")
        self.checked_as = []

    async def exec(self, command, user=None, env=None, cwd=None, timeout_sec=None):
        result = await super().exec(command, user, env, cwd, timeout_sec)
        if "python3 --version" in command:
            self.checked_as.append(user)
            result.return_code, result.stderr = 127, "python3: command not found"
        return result


def test_install_fails_when_the_agent_cannot_run_python3_and_jq(tmp_path):
    # Harbor only warns when it finds no package manager, and checks as root; the trial must not run without the tools.
    shell = UnknownManagerImage()
    agent = ExtensionPi(logs_dir=tmp_path, model_name="anthropic/claude-sonnet-5-5", pi="default")
    with pytest.raises(NonZeroAgentExitCodeError):
        asyncio.run(agent.install(shell))
    assert shell.checked_as == [None]  # The agent's own user, not root.
    assert not any("nvm-sh/nvm" in command for command, _ in shell.calls)
    assert agent._install_env == {}


class ContainerShell(Shell):
    """Keeps each uploaded file's bytes by its path in the container."""

    default_user = None

    def __init__(self):
        super().__init__()
        self.files = {}

    async def upload_file(self, source_path, target_path) -> None:
        self.files[str(target_path)] = Path(source_path).read_bytes()


CODEMODE = {"defaultTools": ["+codemode"], "codemode": {"mode": "only"}}
ZAPIER = MCPServerConfig(name="zapier", transport="streamable-http", url="http://zapier:8000/mcp")
NOTES = MCPServerConfig(name="notes", transport="stdio", command="notes-mcp", args=["--ro"])


def configured(tmp_path, monkeypatch, arm: dict) -> tuple[ExtensionPi, ContainerShell]:
    (tmp_path / "token").write_text("sk-ant-oat01-test")
    monkeypatch.setenv(TOKEN_FILE_ENV, str(tmp_path / "token"))
    agent = ExtensionPi(
        logs_dir=tmp_path / "logs",
        model_name="anthropic/claude-sonnet-5-5",
        mcp_servers=[ZAPIER, NOTES],
        **agent_kwargs(arm),
    )
    container = ContainerShell()
    asyncio.run(agent.configure(container))
    return agent, container


def stock_arm(tmp_path, spec: str) -> dict:
    return cli.plan_arms(tmp_path, {"arm": spec}, "pi-shellmode")["arm"]


@pytest.mark.parametrize(
    "spec, settings, name",
    [
        ("pi:default", None, "pi-default"),
        ("pi:codemode", CODEMODE, "pi-codemode"),
        ("pi:direct", None, "pi-direct"),
        ("main", None, "pi-shellmode-main"),
    ],
)
def test_an_arm_gets_its_presets_settings_and_only_a_shellmode_arm_gets_the_extension(
    tmp_path, monkeypatch, spec, settings, name
):
    if spec.startswith("pi:"):
        arm = stock_arm(tmp_path, spec)
    else:
        (tmp_path / "pi-shellmode.tar").write_bytes(b"tar")
        arm = {
            "extension": "pi-shellmode",
            "ref": spec,
            "commit": "0" * 40,
            "package": str(tmp_path / "pi-shellmode.tar"),
            "sha256": "0",
        }
    agent, container = configured(tmp_path, monkeypatch, arm)

    written = container.files.get("/root/.pi/agent/settings.json")
    assert (json.loads(written) if written else None) == settings
    if settings:
        assert any(command.endswith("chmod 600 /root/.pi/agent/settings.json") for command, _ in container.calls)
    extension = [path for path, data in container.files.items() if data == b"tar"]
    assert bool(extension) == (name == "pi-shellmode-main")
    assert agent.to_agent_info().name == name


def mcp_json(container: ContainerShell) -> dict:
    return json.loads(container.files["/root/.pi/agent/mcp.json"])["mcpServers"]


def recorded_exposure(agent: ExtensionPi) -> str:
    context = AgentContext()
    agent.populate_context_post_run(context)
    return context.metadata["settings"]["mcp_exposure"]


def test_the_direct_arm_declares_every_task_mcp_server_direct_and_records_it(tmp_path, monkeypatch):
    agent, container = configured(tmp_path, monkeypatch, stock_arm(tmp_path, "pi:direct"))
    assert mcp_json(container) == {
        "zapier": {"url": "http://zapier:8000/mcp", "exposure": "direct"},
        "notes": {"command": "notes-mcp", "args": ["--ro"], "exposure": "direct"},
    }
    assert recorded_exposure(agent) == "direct"


@pytest.mark.parametrize(
    "arm",
    [
        {"pi": "default", "settings": {}, "exposure": None},
        # A plan written before presets had an exposure.
        {"pi": "default", "settings": {}},
    ],
)
def test_an_arm_without_an_exposure_leaves_pi_its_default(tmp_path, monkeypatch, arm):
    agent, container = configured(tmp_path, monkeypatch, arm)
    assert mcp_json(container) == {
        "zapier": {"url": "http://zapier:8000/mcp"},
        "notes": {"command": "notes-mcp", "args": ["--ro"]},
    }
    assert recorded_exposure(agent) == "pi default (codemode)"


CATALOGS = sorted(
    cli.pack.REPO.glob("extensions/*/node_modules/@earendil-works/pi-ai/dist/providers/data/anthropic.json")
)


@pytest.mark.skipif(not CATALOGS, reason="needs a package's node_modules (pnpm install)")
def test_the_prices_are_pi_s_catalog_prices():
    models = json.loads(CATALOGS[0].read_text(encoding="utf-8"))["anthropic-messages"]
    for model, prices in PRICES.items():
        cost = models[f"chat:{model}"]["cost"]
        assert prices == (cost["input"], cost["output"], cost["cacheRead"], cost["cacheWrite"]), model


def test_an_idle_arm_waits_before_every_nth_step_that_continues_the_session(tmp_path, monkeypatch):
    container = Container(tmp_path / "container")
    waits = []

    async def pi_exits_cleanly(self, instruction, environment, context):
        log = container.path((self.environment_logs_dir / self._OUTPUT_FILENAME).as_posix())
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("")

    async def sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr(Pi, "run", pi_exits_cleanly)
    monkeypatch.setattr(pi_agent.asyncio, "sleep", sleep)
    agent = ExtensionPi(
        logs_dir=tmp_path / "host", model_name="anthropic/claude-sonnet-5-5", **ARM, idle_sec=360, idle_every=2
    )
    for step in range(6):
        agent._resume = step > 0
        asyncio.run(agent.run("do it", container, AgentContext()))
    # The first step starts the session; of the five that continue it, the second and fourth wait.
    assert agent.idled == [2, 4]
    assert waits == [360, 360]
