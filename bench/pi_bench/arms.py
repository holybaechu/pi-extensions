"""An experiment's arms, from the specs `ab` and `dry` take.

A git ref, or `worktree`, is the extension packed from that ref. `pi:<preset>` is stock Pi with no extension and the
preset's ~/.pi/agent/settings.json and MCP exposure. A git ref name cannot hold a colon, so the prefix tells the two
apart. `freehand` is Microsoft's Freehand harness at the commit bench/pyproject.toml pins (freehand_agent.py).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Literal

CANDIDATE = "candidate"
BASELINE = "baseline"
STOCK = "pi:"
FREEHAND = "freehand"
McpExposure = Literal["codemode", "deferred", "direct", "hidden"]  # Pi 1.10's


@dataclass(frozen=True)
class Preset:
    settings: dict  # settings.json; an empty one writes no file
    exposure: McpExposure | None = None  # set on each task MCP server in mcp.json; None leaves Pi's default, codemode


PRESETS: dict[str, Preset] = {
    "default": Preset({}),  # what a user has after installing Pi
    # Codemode in its `only` mode: the model sees codemode alone and reaches every other tool from scripts.
    "codemode": Preset({"defaultTools": ["+codemode"], "codemode": {"mode": "only"}}),
    # Each task MCP tool declared to the model like a built-in one.
    "direct": Preset({}, "direct"),
}
NAME = re.compile(r"[a-z][a-z0-9-]*")


def preset(spec: str) -> str | None:
    """The preset a `pi:<preset>` spec names, or None for a git ref. Refuses an unknown preset."""
    if not spec.startswith(STOCK):
        return None
    if (name := spec.removeprefix(STOCK)) not in PRESETS:
        raise ValueError(f"{spec}: no such preset; known: {', '.join(STOCK + known for known in PRESETS)}")
    return name


def named(candidate: str, baselines: list[str]) -> dict[str, str]:
    """Each arm's spec by arm name, baselines first. One unnamed baseline is `baseline`; several are each name=spec."""
    if len(baselines) == 1 and "=" not in baselines[0]:
        baselines = [f"{BASELINE}={baselines[0]}"]
    specs = {}
    for entry in baselines:
        name, equals, spec = entry.partition("=")
        if not equals:
            raise ValueError(f"{entry}: with several baselines, name each one as name=spec")
        if not NAME.fullmatch(name) or name == CANDIDATE:
            raise ValueError(f"{name}: an arm name matches [a-z][a-z0-9-]* and is not {CANDIDATE}")
        if name in specs:
            raise ValueError(f"{name}: two baselines have this name")
        specs[name] = spec
    specs[CANDIDATE] = candidate
    for spec in specs.values():
        preset(spec)
    return specs


def probe_named(entries: list[str]) -> dict[str, str]:
    """Each probe arm's spec by name: name=spec as given, or a bare spec named after its preset or its git ref."""
    specs = {}
    for entry in entries:
        name, equals, spec = entry.partition("=")
        if not equals:
            spec, name = entry, re.sub(r"[^a-z0-9]+", "-", entry.removeprefix(STOCK).lower()).strip("-")
        if not NAME.fullmatch(name):
            raise ValueError(f"{entry}: an arm name matches [a-z][a-z0-9-]*; name it as name=spec")
        if name in specs:
            raise ValueError(f"{name}: two arms have this name")
        preset(spec)
        specs[name] = spec
    return specs


def freehand_commit() -> str:
    """The Freehand commit installed from bench/pyproject.toml's pin."""
    from importlib.metadata import distribution

    return json.loads(distribution("freehand-ai").read_text("direct_url.json") or "{}")["vcs_info"]["commit_id"]


def freehand_arm() -> dict:
    import freehand

    return {"freehand": freehand_commit(), "version": freehand.__version__}


def agent_import(arm: dict) -> str:
    """The Harbor agent that runs one plan["arms"] entry."""
    if "freehand" in arm:
        return "pi_bench.freehand_agent:BenchFreehand"
    return "pi_bench.pi_agent:ExtensionPi"


def agent_kwargs(arm: dict) -> dict:
    """The agent's kwargs for one plan["arms"] entry. A plan made before presets had an exposure has none."""
    if "freehand" in arm:
        return {"commit": arm["freehand"]}
    if "pi" in arm:
        return {"pi": arm["pi"], "settings": arm["settings"], "exposure": arm.get("exposure")}
    return {"extension": arm["extension"], "ref": arm["ref"], "package": arm["package"]}


def describe(arm: dict) -> str:
    if "freehand" in arm:
        return f"{FREEHAND} ({arm['freehand'][:12]})"
    return f"{STOCK}{arm['pi']}" if "pi" in arm else f"{arm['ref']} ({arm['commit'][:12]})"
