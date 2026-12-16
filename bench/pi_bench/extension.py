"""What the shared harness takes from one extension's package: its name, its suite, and its own dry checks.

A package with a bench has extensions/<name>/bench/ holding its suite.toml and a module named after it, with `-` as
`_`, that defines EXTENSION. Everything else is the harness's.
"""

from __future__ import annotations

import importlib.util
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from pi_bench import session

HARNESS = Path(__file__).resolve().parents[1]
REPO = HARNESS.parent
EXTENSIONS = "extensions"  # the dir under REPO holding one dir per extension


@dataclass(frozen=True)
class DryRun:
    """One arm's dry run, as dry read it."""

    arm: dict  # its plan["arms"] entry
    records: list[dict]  # the stub's saved requests, in order
    probe: str  # what the stub's probe printed, as tool results carried it
    steps: int
    mcp_servers: list[str]
    measured: dict  # what report.measured read from the trial


@dataclass(frozen=True)
class Extension:
    # The tools its arm declares in place of Pi's read, bash, edit and write; None keeps Pi's own, and codemode for MCP.
    tools: tuple[str, ...] | None = None
    # A command the stub's bash probe also runs, for this request body; None for none.
    stub_command: Callable[[dict], str | None] = lambda body: None
    # Its own dry checks, on its arm and on stock arms.
    dry_failures: Callable[[DryRun], list[str]] = lambda run: []
    # A smoke run's verdict from its session; None when the extension has no smoke task.
    smoke_verdict: Callable[[session.Session], str] | None = None


@dataclass(frozen=True)
class Package:
    """A package with a bench. Its runs, jobs and results live in its bench dir; task sources live in the harness."""

    name: str  # the dir under extensions/ and the tar's prefix; the npm name before the packages took a scope
    bench: Path  # extensions/<name>/bench
    extension: Extension = field(repr=False)
    suite: dict = field(repr=False)  # its suite.toml

    @property
    def runs(self) -> Path:
        return self.bench / "runs"

    @property
    def jobs(self) -> Path:
        return self.bench / "jobs"

    @property
    def results(self) -> Path:
        return self.bench / "results"

    @property
    def frozen(self) -> Path:
        return self.bench / "frozen.json"


def names() -> list[str]:
    """The packages with a bench."""
    return sorted(path.parent.parent.name for path in (REPO / EXTENSIONS).glob("*/bench/suite.toml"))


def load(name: str) -> Package:
    bench = REPO / EXTENSIONS / name / "bench"
    module = name.replace("-", "_")
    spec = importlib.util.spec_from_file_location(module, bench / f"{module}.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return Package(name, bench, loaded.EXTENSION, tomllib.loads((bench / "suite.toml").read_text(encoding="utf-8")))
