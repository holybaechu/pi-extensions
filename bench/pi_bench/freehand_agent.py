"""Harbor's Freehand agent, set up the way a Freehand user with a Claude subscription and the task's MCP server has it.

Harbor imports this as `pi_bench.freehand_agent:BenchFreehand`. It is Freehand's own Harbor adapter
(freehand.integrations.harbor:FreehandAgent, from the commit bench/pyproject.toml pins), unchanged but for what a
benchmark of this bench needs:
- the model reaches Anthropic through freehand_proxy.py in the container, which sends the subscription token as Pi's
  arms send theirs (the adapter's own transport takes only an API key);
- the task's MCP servers go in ~/.freehand/config.json, `freehand` on PATH runs the pinned source's CLI, and the task
  opens with the <mcp_servers> note Freehand's own session writes (the adapter leaves MCP out);
- the status line's prices are the model's real ones, which the bench's cost uses too (the adapter pins flat GPT
  prices);
- the reasoning effort is the Pi arms' (Pi's default, medium), not the adapter's high.

Kwargs:
- commit: the Freehand commit, recorded in the run's metadata
- endpoint: dry runs only, the base URL that replaces Anthropic's
"""

from __future__ import annotations

import json
import shlex
import shutil
import tempfile
from pathlib import Path
from typing import Any

import freehand
from freehand import mcp as freehand_mcp
from freehand.integrations.harbor import FreehandAgent
from harbor.agents.capabilities import AgentCapabilities
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

from pi_bench.pi_agent import ANTHROPIC_URL, PRICES, read_token

FREEHAND_IMPORT = "pi_bench.freehand_agent:BenchFreehand"
PROXY = Path(__file__).with_name("freehand_proxy.py")
PROXY_PORT = 18765
SRC = Path(freehand.__file__).resolve().parent
EFFORT = "medium"  # Pi 1.10's defaultThinkingLevel, which every Pi arm runs at
OPT = "/opt/pi-bench-freehand"
# The runtime is stdlib-only but for its Anthropic provider, which imports the SDK. The adapter installs none, so the
# version the bench's own environment resolves from freehand-ai's pin goes in, as a Freehand user's install would have.
ANTHROPIC_SDK = "anthropic==1.17.0"
LAUNCHER = """#!/usr/bin/env python3
import sys
sys.path.insert(0, "/opt/pi-bench-freehand/src")
from freehand.cli import main
sys.exit(main())
"""


class FreehandRunError(RuntimeError):
    """Freehand's loop ended in an error, such as a failed model call. Raising it records the error on the trial, so
    the job's error policy skips grading, and the bench classifies the message as it does Pi's errors."""


class _RunEnv:
    """The environment, but Freehand's runner gets the variable its config names for the key. The proxy replaces the
    placeholder with the subscription token."""

    def __init__(self, inner: BaseEnvironment) -> None:
        self._inner = inner

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    async def exec(self, command: str, *args, env: dict[str, str] | None = None, **kwargs):
        if command.endswith("/src/run.sh"):
            env = {**(env or {}), "PI_BENCH_FREEHAND_KEY": "via-proxy"}
        return await self._inner.exec(command, *args, env=env, **kwargs)


class BenchFreehand(FreehandAgent):
    # The adapter declares none; setup() wires the task's servers into Freehand's own MCP client.
    capabilities = FreehandAgent.capabilities.model_copy(update={"mcp_servers": True, "mcp_http_headers": True})

    def __init__(self, *args, commit: str | None = None, endpoint: str | None = None, **kwargs) -> None:
        kwargs.pop("handoff", None)  # AutomationBench asks for no handoff note
        super().__init__(*args, **kwargs)
        self.commit, self.endpoint = commit, endpoint
        self._task_mcp_servers = list(self.mcp_servers or [])

    @staticmethod
    def name() -> str:
        return "freehand-bench"

    def _model(self) -> str:
        return (self.model_name or "").split("/", 1)[-1]

    def _config(self) -> dict[str, Any]:
        cfg = super()._config()
        inp, out, read, write = PRICES[self._model()]
        cfg.update(
            provider="anthropic",
            api_base=f"http://127.0.0.1:{PROXY_PORT}",
            api_key_env="PI_BENCH_FREEHAND_KEY",
            reasoning_effort=EFFORT,
            pricing_per_token={
                "input": inp / 1e6,
                "cached_input": read / 1e6,
                "cache_write": write / 1e6,
                "output": out / 1e6,
            },
        )
        return cfg

    async def _root(self, environment: BaseEnvironment, command: str) -> None:
        result = await environment.exec(f"sh -c {shlex.quote(command)} 2>&1", user="root")
        if result.return_code != 0:
            raise RuntimeError(f"freehand setup: {command[:120]}: {(result.stdout or '')[-600:]}")

    async def setup(self, environment: BaseEnvironment) -> None:
        await super().setup(environment)  # python3, and the session root
        await self._root(
            environment,
            "python3 -c 'import anthropic' 2>/dev/null || {"
            " { command -v pip3 >/dev/null || { export DEBIAN_FRONTEND=noninteractive; apt-get update -qq"
            " && apt-get install -y -qq --no-install-recommends python3-pip; }; }"
            f" && pip3 install -q --disable-pip-version-check --break-system-packages '{ANTHROPIC_SDK}'; }}",
        )
        with tempfile.TemporaryDirectory() as scratch:
            stage = Path(scratch)
            shutil.copytree(SRC, stage / "src" / "freehand", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            shutil.copy(PROXY, stage / "freehand_proxy.py")
            (stage / "freehand").write_text(LAUNCHER, encoding="utf-8")
            (stage / "token").write_text(read_token(), encoding="utf-8")
            await environment.upload_dir(stage, OPT)
        await self._root(
            environment,
            f"chmod -R a+rX {OPT} && chmod 755 {OPT}/freehand && ln -sf {OPT}/freehand /usr/local/bin/freehand"
            f" && chmod 600 {OPT}/token",
        )
        upstream = self.endpoint or ANTHROPIC_URL
        await self._root(
            environment,
            f"nohup python3 {OPT}/freehand_proxy.py {PROXY_PORT} {OPT}/token {shlex.quote(upstream)} "
            f"{shlex.quote(self.root)}/log/proxy-requests.jsonl > {OPT}/proxy.log 2>&1 &"
            f" for i in $(seq 50); do python3 -c 'import socket; socket.create_connection((\"127.0.0.1\", {PROXY_PORT}), 1)'"
            " 2>/dev/null && exit 0; sleep 0.2; done; cat " + f"{OPT}/proxy.log; exit 1",
        )
        if self._task_mcp_servers:
            servers = {
                server.name: (
                    {"url": server.url, **({"headers": server.headers} if server.headers else {})}
                    if server.transport != "stdio"
                    else {"command": server.command, "args": server.args}
                )
                for server in self._task_mcp_servers
            }
            config = shlex.quote(json.dumps({"mcp_servers": servers}, indent=1))
            await environment.exec(f'mkdir -p "$HOME/.freehand" && printf %s {config} > "$HOME/.freehand/config.json"')

    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        if self._task_mcp_servers:
            # What Freehand's own session puts ahead of a person's first message when servers are set up.
            note = freehand_mcp.note([server.name for server in self._task_mcp_servers], "freehand mcp")
            instruction = f"<context>\n{note}\n</context>\n\n{instruction}"
        await super().run(instruction, _RunEnv(environment), context)
        meta = dict(context.metadata or {})
        context.metadata = {
            **meta,
            "turns": int(meta.get("turn") or 0),
            "cache_write_tokens": int(meta.get("cache_write_tokens") or 0),
            "settings": {
                "freehand": freehand.__version__,
                "commit": self.commit,
                "thinking": EFFORT,
                "mcp_servers": [server.name for server in self._task_mcp_servers],
                "endpoint": "stub" if self.endpoint else "anthropic",
            },
        }
        if meta.get("status") in ("error", "stopped_usage_limit"):
            stderr = await environment.exec(f"tail -c 3000 {shlex.quote(self.root)}/log/stderr.log")
            raise FreehandRunError(f"freehand ended {meta.get('status')}: {(stderr.stdout or '')[-2000:]}")
