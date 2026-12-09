import asyncio
import json
import shutil
from pathlib import Path

import pytest
from harbor.agents.installed.pi import Pi
from harbor.models.agent.context import AgentContext

import cli
from arms import agent_kwargs
from palimpsest_agent import (HANDOFF, PRICES, PROBE, TOKEN_FILE_ENV, PalimpsestPi, PiRunError,
                              grade_handoff)
from telltale import hits

RATE_LIMITED = '429 {"type":"error","error":{"type":"rate_limit_error","message":"rate limited"}}'


class Shell:
    default_user = None

    def __init__(self):
        self.calls = []

    async def exec(self, command, user=None, env=None, cwd=None, timeout_sec=None):
        self.calls.append((command, env or {}))
        return type("Result", (), {"return_code": 0, "stdout": "/root", "stderr": ""})()


class Container(Shell):
    """Pi's logs stay in the container until Harbor copies them to the host, after run() returns."""

    def __init__(self, root):
        super().__init__()
        self.root = root

    def path(self, inside: str):
        return self.root / inside.lstrip("/")

    async def download_file(self, source_path, target_path) -> None:
        shutil.copyfile(self.path(str(source_path)), target_path)


def run_pi(tmp_path, monkeypatch, *messages: dict, probe: bool = False) -> tuple[PalimpsestPi, Container, list[str]]:
    container = Container(tmp_path / "container")
    instructions = []

    async def pi_exits_cleanly(self, instruction, environment, context):
        instructions.append(instruction)
        log = container.path((self.environment_logs_dir / self._OUTPUT_FILENAME).as_posix())
        log.parent.mkdir(parents=True)
        log.write_text("\n".join(json.dumps({"type": "message_end", "message": m}) for m in messages))

    monkeypatch.setattr(Pi, "run", pi_exits_cleanly)
    agent = PalimpsestPi(logs_dir=tmp_path / "host", model_name="anthropic/claude-sonnet-5-5", palimpsest="main",
                         package="x.tar", probe=probe)
    asyncio.run(agent.run("do it", container, AgentContext()))
    return agent, container, instructions


def test_a_run_that_ended_in_an_api_error_fails_the_agent(tmp_path, monkeypatch):
    with pytest.raises(PiRunError, match="rate_limit_error"):
        run_pi(tmp_path, monkeypatch, {"role": "assistant", "stopReason": "stop"},
               {"role": "assistant", "stopReason": "error", "errorMessage": RATE_LIMITED})


def test_a_run_that_finished_passes(tmp_path, monkeypatch):
    run_pi(tmp_path, monkeypatch, {"role": "assistant", "stopReason": "error", "errorMessage": RATE_LIMITED},
           {"role": "assistant", "stopReason": "stop"})


@pytest.mark.parametrize("note, grade", [
    (None, "missing"),
    ("status: done\nadded the parser\n", "ok"),
    ("  status: blocked  \r\nno data file\n", "ok"),
    ("status: done\n\nadded the parser\n", "malformed"),
    ("status: done\n", "malformed"),
    ("Status: Done\nadded the parser\n", "malformed"),
    ("status: finished\nadded the parser\n", "malformed"),
    ("", "malformed"),
])
def test_the_handoff_note_is_graded_on_its_first_two_lines(note, grade):
    assert grade_handoff(note) == grade


def test_the_probe_says_nothing_that_tells_the_model_it_is_measured():
    assert hits(PROBE) == []


@pytest.mark.parametrize("note, grade", [("status: done\nadded the parser\n", "ok"), (None, "missing")])
def test_a_probed_run_asks_for_the_note_first_and_grades_the_copy_harbor_brings_back(tmp_path, monkeypatch, note,
                                                                                    grade):
    agent, container, instructions = run_pi(tmp_path, monkeypatch, {"role": "assistant", "stopReason": "stop"},
                                            probe=True)
    assert instructions == [f"{PROBE}\n\ndo it"]
    copies = [command for command, _ in container.calls if f"cp ~/{HANDOFF} " in command]
    assert len(copies) == 1 and copies[0].endswith(f"; cp ~/{HANDOFF} /logs/agent/{HANDOFF} 2>/dev/null || true")
    if note is not None:
        (tmp_path / "host").mkdir(exist_ok=True)
        (tmp_path / "host" / HANDOFF).write_text(note, encoding="utf-8")
    context = AgentContext()
    agent.populate_context_post_run(context)
    assert context.metadata["probe"] == grade
    assert context.metadata["settings"]["probe"] is True


def test_an_unprobed_run_keeps_the_instruction_and_has_no_probe(tmp_path, monkeypatch):
    agent, container, instructions = run_pi(tmp_path, monkeypatch, {"role": "assistant", "stopReason": "stop"})
    assert instructions == ["do it"]
    assert not [command for command, _ in container.calls if HANDOFF in command]
    context = AgentContext()
    agent.populate_context_post_run(context)
    assert "probe" not in context.metadata


def test_a_probed_run_that_failed_before_the_copy_has_no_probe(tmp_path, monkeypatch):
    async def pi_times_out(self, instruction, environment, context):
        raise TimeoutError

    monkeypatch.setattr(Pi, "run", pi_times_out)
    agent = PalimpsestPi(logs_dir=tmp_path, model_name="anthropic/claude-sonnet-5-5", palimpsest="main",
                         package="x.tar", probe=True)
    with pytest.raises(TimeoutError):
        asyncio.run(agent.run("do it", Container(tmp_path / "container"), AgentContext()))
    context = AgentContext()
    agent.populate_context_post_run(context)
    assert "probe" not in context.metadata


def test_a_resumed_step_counts_only_its_own_turns_and_cache_writes_as_harbor_counts_its_cost(tmp_path, monkeypatch):
    container = Container(tmp_path / "container")
    session = tmp_path / "host" / "pi" / "sessions" / "s.jsonl"

    def reply(cache_write: int) -> str:
        message = {"role": "assistant", "stopReason": "stop", "usage": {
            "input": 10, "output": 5, "cacheRead": 0, "cacheWrite": cache_write, "cost": {"total": 0.01}}}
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
    agent = PalimpsestPi(logs_dir=tmp_path / "host", model_name="anthropic/claude-sonnet-5-5", palimpsest="main",
                         package="x.tar")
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
    agent = PalimpsestPi(logs_dir=tmp_path, model_name="anthropic/claude-sonnet-5-5", palimpsest="main",
                         package="x.tar")
    asyncio.run(agent.install(shell))
    nvm = [env for command, env in shell.calls if "nvm-sh/nvm" in command]
    assert nvm == [{"XDG_CONFIG_HOME": ""}]
    asyncio.run(agent.exec_as_agent(shell, "pi -p hi"))
    assert shell.calls[-1][1] == {}


class ContainerShell(Shell):
    """Keeps each uploaded file's bytes by its path in the container."""

    def __init__(self):
        super().__init__()
        self.files = {}

    async def upload_file(self, source_path, target_path) -> None:
        self.files[str(target_path)] = Path(source_path).read_bytes()


@pytest.mark.parametrize("spec, name", [("pi:default", "pi-default"), ("main", "pi-palimpsest-main")])
def test_only_a_palimpsest_arm_gets_the_extension_and_the_default_preset_writes_no_settings(tmp_path, monkeypatch,
                                                                                            spec, name):
    (tmp_path / "token").write_text("sk-ant-oat01-test")
    monkeypatch.setenv(TOKEN_FILE_ENV, str(tmp_path / "token"))
    if spec.startswith("pi:"):
        arm = cli.plan_arms(tmp_path, {"arm": spec})["arm"]
    else:
        (tmp_path / "pi-palimpsest.tar").write_bytes(b"tar")
        arm = {"palimpsest": spec, "commit": "0" * 40, "tree": "1" * 40,
               "package": str(tmp_path / "pi-palimpsest.tar"), "sha256": "0"}
    agent = PalimpsestPi(logs_dir=tmp_path / "logs", model_name="anthropic/claude-sonnet-5-5", **agent_kwargs(arm))
    container = ContainerShell()
    asyncio.run(agent.configure(container))

    assert "/root/.pi/agent/settings.json" not in container.files
    extension = [path for path, data in container.files.items() if data == b"tar"]
    assert bool(extension) == (name == "pi-palimpsest-main")
    assert agent.to_agent_info().name == name


CATALOG = cli.BENCH.parent / "node_modules" / "@earendil-works" / "pi-ai" / "dist" / "providers" / "data" / "anthropic.json"


@pytest.mark.skipif(not CATALOG.is_file(), reason="needs the repo's node_modules (pnpm install)")
def test_the_prices_are_pi_s_catalog_prices():
    models = json.loads(CATALOG.read_text(encoding="utf-8"))["anthropic-messages"]
    for model, prices in PRICES.items():
        cost = models[f"chat:{model}"]["cost"]
        assert prices == (cost["input"], cost["output"], cost["cacheRead"], cost["cacheWrite"]), model
