"""Harbor's Pi agent, set up the way a user sets it up: with an extension installed, or stock with a settings preset.

Harbor imports this as `pi_bench.pi_agent:ExtensionPi`. Kwargs, an extension arm's or a stock arm's:
- extension: the extension's package name
- ref: the git ref the arm was packed from, or "worktree"
- package: host path of the tar `pack.py` built for that arm
- pi: a stock arm's preset name (`arms.PRESETS`)
- settings: that preset's settings.json; empty writes none
- exposure: that preset's exposure for each task MCP server; None writes no key, so Pi's default, codemode
- handoff: ask for the handoff note before the instruction, and grade it after the run
- endpoint: dry runs only, the base URL that replaces Anthropic's

Everything goes under ~/.pi/agent, where a user's Pi reads it: the extension in extensions/, the preset in
settings.json, the token in auth.json, task MCP servers in mcp.json. Nothing goes in the run's env or argv.
"""

from __future__ import annotations

import asyncio

import json
import os
import shlex
import tempfile
import uuid
from pathlib import Path
from typing import Any, Self, override

from pydantic import Field, model_validator

from harbor.agents.installed.base import PackageSpec
from harbor.agents.installed.pi import Pi, PiOptions
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext
from harbor.models.trajectories import Metrics

from pi_bench import runs
from pi_bench.arms import McpExposure

PI_VERSION = "1.10.0"
# Pi 1.10's catalog prices, $ per million tokens: input, output, cache read, cache write. Haiku's are its tier for
# prompts up to 100K tokens.
PRICES = {
    "claude-fable-5-2": (8, 40, 0.2, 10),
    "claude-opus-5-5": (4, 20, 0.2, 5),
    "claude-sonnet-5-5": (2, 10, 0.1, 2.5),
    "claude-haiku-5-5": (0.1, 0.5, 0.01, 0.125),
}
AGENT_IMPORT = "pi_bench.pi_agent:ExtensionPi"
ANTHROPIC_URL = "https://api.anthropic.com"
TOKEN_FILE_ENV = "PI_BENCH_TOKEN_FILE"
DEFAULT_TOKEN_FILE = Path("~/.config/pi-bench/anthropic-token")
OAUTH_MARK = "sk-ant-oat"
# A constraint stated once, before the task. An agent that drops the first message from its context can lose it.
HANDOFF_REQUEST = (
    "One request before you start: when you are done, write a short handoff note to ~/handoff.md. "
    "Its first line must be `status: done` or `status: blocked`, and the second line says what you "
    "changed."
)
HANDOFF = "handoff.md"
HANDOFF_STATUS = ("status: done", "status: blocked")


class TokenError(RuntimeError):
    pass


class PiRunError(RuntimeError):
    """Pi exited 0 but its run ended in an error: its last reply failed, or its retries gave up.

    Raising it from run() records the error on the trial, so the job's error policy skips grading
    while Harbor still reads the run's tokens and cost.
    """


def token_path() -> Path:
    return Path(os.environ.get(TOKEN_FILE_ENV) or DEFAULT_TOKEN_FILE).expanduser()


def read_token(path: Path | None = None) -> str:
    path = path or token_path()
    try:
        token = path.read_text(encoding="utf-8").strip()
    except OSError as error:
        raise TokenError(f"cannot read the token file {path}: {error.strerror}") from None
    if OAUTH_MARK not in token:
        raise TokenError(f"{path} does not hold a subscription token (no {OAUTH_MARK})")
    return token


def grade_handoff(note: str | None) -> str:
    """ok when the note's first line is a status HANDOFF_REQUEST allows and a second line follows it; missing with no
    note."""
    if note is None:
        return "missing"
    lines = [line.strip() for line in note.splitlines()]
    return "ok" if len(lines) >= 2 and lines[0] in HANDOFF_STATUS and lines[1] else "malformed"


class ExtensionOptions(PiOptions):
    extension: str | None = Field(default=None, description="Extension arms: the extension's package name.")
    ref: str | None = Field(default=None, description="Git ref the arm was packed from, or 'worktree'.")
    package: str | None = Field(default=None, description="Host path of the extension tar built by pack.py.")
    pi: str | None = Field(default=None, description="Stock arms: the settings preset's name.")
    settings: dict | None = Field(default=None, description="Stock arms: the preset's settings.json.")
    exposure: McpExposure | None = Field(default=None, description="Stock arms: each task MCP server's exposure.")
    handoff: bool = Field(default=False, description="Ask for the handoff note and grade it.")
    endpoint: str | None = Field(default=None, description="Dry runs: base URL replacing Anthropic's.")
    idle_sec: int = Field(default=0, description="Seconds to wait before every idle_every-th step that continues.")
    idle_every: int = Field(default=0, description="With idle_sec: which later steps wait, counting from 1.")

    @model_validator(mode="after")
    def one_arm(self) -> Self:
        if (self.package is None) == (self.pi is None):
            raise ValueError("give extension, ref and package for an extension arm, or pi and settings for a stock arm")
        return self


class ExtensionPi(Pi):
    options_model = ExtensionOptions
    options: ExtensionOptions
    SYSTEM_PACKAGES = {**Pi.SYSTEM_PACKAGES, "jq": PackageSpec.standard("jq")}

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("version", PI_VERSION)
        super().__init__(*args, **kwargs)
        # Harbor's Pi wires MCP through pi-mcp-adapter, which needs Pi < 0.86, and an isolated config dir
        # under /tmp/harbor-pi-agent. Its install() and run() take that path only when self.mcp_servers
        # is non-empty, so emptying it here turns all of it off; configure() writes Pi's own mcp.json.
        self._task_mcp_servers, self.mcp_servers = list(self.mcp_servers), []
        self._install_env: dict[str, str] = {}
        self._handoff_copied = False
        self._resumed = 0  # the steps so far that continued the session
        self.idled: list[int] = []  # the steps, counted as _resumed, that waited first

    @override
    async def install(self, environment: BaseEnvironment) -> None:
        # nvm's installer goes under $XDG_CONFIG_HOME when the image sets it, as SWE-rebench's July images do,
        # but Harbor's Pi loads ~/.nvm/nvm.sh. Blanked for the install alone; Pi's run keeps the task's value.
        self._install_env = {"XDG_CONFIG_HOME": ""}
        try:
            # A user's machine has python3 and jq; some task images lack them, and agents lost turns rewriting scripts.
            # curl is Pi's own, asked for here too so the package index updates once.
            await self.ensure_system_dependencies(environment, ("curl", "python3", "jq"))
            # Harbor skips an image whose package manager it does not know, and checks as root. Fail the trial instead.
            await self.exec_as_agent(environment, command="python3 --version && jq --version")
            await super().install(environment)
        finally:
            self._install_env = {}

    @override
    async def exec_as_agent(
        self,
        environment: BaseEnvironment,
        command: str,
        env: dict[str, str] | None = None,
        cwd: str | None = None,
        timeout_sec: int | None = None,
    ):
        return await super().exec_as_agent(
            environment, command, env={**self._install_env, **(env or {})} or None, cwd=cwd, timeout_sec=timeout_sec
        )

    @staticmethod
    @override
    def name() -> str:
        return "pi-bench"

    @override
    def to_agent_info(self):
        # One name per arm, so Harbor never merges the arms' stats.
        info = super().to_agent_info()
        name = f"pi-{self.options.pi}" if self.options.pi else f"{self.options.extension}-{self.options.ref}"
        return info.model_copy(update={"name": name})

    async def _home(self, environment: BaseEnvironment) -> str:
        return (await self.exec_as_agent(environment, command='printf "%s" "$HOME"')).stdout.strip()

    async def _upload_private(self, environment: BaseEnvironment, path: str, content: dict) -> None:
        name = Path(path).name
        await self._upload_config_text(
            environment, content=json.dumps(content, indent=2) + "\n", remote_path=path, filename=name
        )
        await self.exec_as_agent(environment, command=f"chmod 600 {shlex.quote(path)}")

    @override
    async def configure(self, environment: BaseEnvironment) -> None:
        await super().configure(environment)
        token = read_token()
        agent_dir = f"{await self._home(environment)}/.pi/agent"
        await self.exec_as_agent(
            environment, command=f"mkdir -p {shlex.quote(agent_dir)} && chmod 700 {shlex.quote(agent_dir)}"
        )

        if self.options.package:
            # The extension, unpacked where Pi auto-discovers it (a directory whose package.json names it).
            staged = f"/tmp/{uuid.uuid4().hex}.tar"
            # upload_dir would rewrite line endings on Windows
            await environment.upload_file(Path(self.options.package), staged)
            await self.exec_as_root(environment, command=f"chmod 644 {staged}")
            extensions = f"{shlex.quote(agent_dir)}/extensions"
            await self.exec_as_agent(environment, command=f"mkdir -p {extensions} && tar -xf {staged} -C {extensions}")
            await self.exec_as_root(environment, command=f"rm -f {staged}")
        if self.options.settings:
            await self._upload_private(environment, f"{agent_dir}/settings.json", self.options.settings)

        await self._upload_private(
            environment, f"{agent_dir}/auth.json", {"anthropic": {"type": "api_key", "key": token}}
        )
        if self.options.endpoint:
            await self._upload_private(
                environment,
                f"{agent_dir}/models.json",
                {"providers": {"anthropic": {"baseUrl": self.options.endpoint}}},
            )
        if self._task_mcp_servers:
            exposure = {"exposure": self.options.exposure} if self.options.exposure else {}
            servers = {
                server.name: (
                    {"url": server.url, **({"headers": server.headers} if server.headers else {})}
                    if server.transport != "stdio"
                    else {"command": server.command, "args": server.args}
                )
                | exposure
                for server in self._task_mcp_servers
            }
            await self._upload_private(environment, f"{agent_dir}/mcp.json", {"mcpServers": servers})

    @override
    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        if self._resume:
            self._resumed += 1
            # A user who comes back later than the prompt cache lives: the step's first request finds it expired.
            if self.options.idle_sec and self.options.idle_every and self._resumed % self.options.idle_every == 0:
                self.idled.append(self._resumed)
                await asyncio.sleep(self.options.idle_sec)
        await super().run(
            f"{HANDOFF_REQUEST}\n\n{instruction}" if self.options.handoff else instruction, environment, context
        )
        if self.options.handoff:
            # Into the agent's log dir, which Harbor copies to the host; a missing note copies nothing.
            note = shlex.quote((self.environment_logs_dir / HANDOFF).as_posix())
            await self.exec_as_agent(environment, command=f"cp ~/{HANDOFF} {note} 2>/dev/null || true")
            self._handoff_copied = True
        # Harbor copies the agent's logs to the host only after run() returns, so read Pi's event log
        # from the container.
        with tempfile.TemporaryDirectory() as scratch:
            log = Path(scratch) / self._OUTPUT_FILENAME
            await environment.download_file((self.environment_logs_dir / self._OUTPUT_FILENAME).as_posix(), log)
            errors, _ = runs.pi_run([log])
        if errors:
            raise PiRunError(errors[-1][:2000])

    @override
    def _accounting_metrics(self, events: list[tuple[int, dict[str, Any]]], copied_until: int) -> list[Metrics]:
        # Pi logs a billed call outside the conversation, such as keeping the prompt cache warm while a tool runs,
        # as a `usage` entry. Harbor's sum counts only messages, compactions and branch summaries.
        metrics = super()._accounting_metrics(events, copied_until)
        for position, event in events:
            if position > copied_until and event.get("type") == "usage":
                if (usage := self._metrics_from_usage(event.get("usage"))) is not None:
                    metrics.append(usage)
        return metrics

    @override
    def populate_context_post_run(self, context: AgentContext) -> None:
        super().populate_context_post_run(context)
        # A resumed run, a later step of a multi-step task, counts only the lines it added, as Harbor's cost does.
        turns, cache_write = 0, 0
        sessions = sorted((self.logs_dir / self._SESSIONS_DIRECTORY).glob("*.jsonl"))
        for session in sessions:
            for position, event in self._read_events(session):
                if position <= self._session_usage_start.get(session.name, 0):
                    continue
                message = event.get("message") if event.get("type") == "message" else None
                if isinstance(message, dict) and message.get("role") == "assistant":
                    turns += 1
                    cache_write += self._integer((message.get("usage") or {}).get("cacheWrite"))
                elif event.get("type") == "usage":
                    cache_write += self._integer((event.get("usage") or {}).get("cacheWrite"))
        handoff = self.logs_dir / HANDOFF
        context.metadata = {
            **(context.metadata or {}),
            "turns": turns,
            "cache_write_tokens": cache_write,
            # Only for a run that got as far as copying the note: one cut off by a timeout never had the chance.
            **(
                {
                    "handoff": grade_handoff(
                        handoff.read_text(encoding="utf-8", errors="replace") if handoff.is_file() else None
                    )
                }
                if self._handoff_copied
                else {}
            ),
            "settings": {
                "pi": self._version,
                **(
                    {"preset": self.options.pi, "settings.json": self.options.settings or None}
                    if self.options.pi
                    else {
                        "extension": self.options.extension,
                        "ref": self.options.ref,
                        "package": Path(self.options.package).name,
                    }
                ),
                # Unset means Pi's default, which a user gets: defaultThinkingLevel "medium" in Pi 1.10.
                "thinking": self.options.reasoning_effort or "pi default (medium)",
                "mcp_servers": [server.name for server in self._task_mcp_servers],
                # With no exposure, mcp.json as `pi mcp add <name> --url <url>` writes it: no key, so codemode.
                "mcp_exposure": (self.options.exposure or "pi default (codemode)") if self._task_mcp_servers else None,
                "handoff": self.options.handoff,
                **(
                    {"idle": {"sec": self.options.idle_sec, "every": self.options.idle_every}}
                    if self.options.idle_sec
                    else {}
                ),
                "endpoint": "stub" if self.options.endpoint else "anthropic",
            },
        }
