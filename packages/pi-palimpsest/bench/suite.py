from __future__ import annotations

import random
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

BENCH = Path(__file__).resolve().parent
CACHE = BENCH / "cache"
SHELLBENCH_TASKS = CACHE / "shellbench" / "tasks"
AUTOMATIONBENCH_TASKS = BENCH / "automationbench" / "cache" / "tasks"
ERRANDS_TASKS = BENCH / "errands"
LOCAL_TASKS = {"shellbench": SHELLBENCH_TASKS, "automationbench": AUTOMATIONBENCH_TASKS, "errands": ERRANDS_TASKS}
SOURCES = ("swe-rebench", "shellbench", "automationbench", "terminal-bench-science", "errands")
SPLITS = ("dev", "heldout", "long", "long-dev", "errands")


@dataclass(frozen=True)
class Task:
    source: str
    name: str
    published_pass_rate: float | None = None

    @property
    def key(self) -> str:
        return f"{self.source}:{self.name}"

    @property
    def local_dir(self) -> Path | None:
        root = LOCAL_TASKS.get(self.source)
        return root / self.name if root else None

    @property
    def judged(self) -> bool:
        directory = self.local_dir
        return directory is not None and (directory / "tests" / "pi_scorer").is_dir()

    @property
    def steps(self) -> int:
        """The requests a run makes one after another: a fetched local task's [[steps]], else one."""
        config = self.local_dir / "task.toml" if self.local_dir else None
        if config is None or not config.is_file():
            return 1
        return len(tomllib.loads(config.read_text(encoding="utf-8")).get("steps") or []) or 1


@dataclass(frozen=True)
class Selection:
    splits: dict[str, int]
    max_agent_sec: float | None = None
    max_cost_usd: float | None = None
    min_peak_prompt_tokens: int | None = None
    # The fewest tasks a split may keep when too few qualify. A split without one keeps its full count.
    floors: dict[str, int] = field(default_factory=dict)
    # One split and its fewest tasks: when even the floors don't fit, every eligible task goes to it alone.
    fallback: dict[str, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.splits.values())

    @property
    def floored(self) -> int:
        return sum(self.floors.get(split, count) for split, count in self.splits.items())

    @property
    def least(self) -> int:
        return min([self.floored, *self.fallback.values()])

    def sizes(self, eligible: int) -> dict[str, int]:
        """Each split's count from this many eligible tasks: the splits with a floor give up any shortfall, and below
        the floors the fallback split takes them all."""
        if eligible < self.floored and self.fallback:
            return {split: eligible for split in self.fallback}
        sizes, short = dict(self.splits), max(self.total - eligible, 0)
        for split in sorted(self.floors):
            cut = min(short, sizes[split] - self.floors[split])
            sizes[split] -= cut
            short -= cut
        return sizes

    @property
    def by_peak(self) -> bool:
        return self.min_peak_prompt_tokens is not None

    def qualifies(self, rec: dict) -> bool:
        """A graded run that makes its task eligible: within the caps, and solved or, by peak, that large a prompt."""
        caps = (("agent_sec", self.max_agent_sec), ("cost_usd", self.max_cost_usd))
        if not all(cap is None or (rec.get(field) is not None and rec[field] <= cap) for field, cap in caps):
            return False
        if self.by_peak:
            return (rec.get("peak_prompt_tokens") or 0) >= self.min_peak_prompt_tokens
        return rec["status"] == "solved"


def load() -> dict:
    return tomllib.loads((BENCH / "suite.toml").read_text(encoding="utf-8"))


def selections(config: dict | None = None) -> dict[str, Selection]:
    """How `freeze` picks each calibrated source's tasks. A pinned source has none."""
    sections = (config or load())["sources"]
    return {source: Selection(dict(sections[source]["splits"]), sections[source].get("max_agent_sec"),
                              sections[source].get("max_cost_usd"), sections[source].get("min_peak_prompt_tokens"),
                              dict(sections[source].get("floors", {})), dict(sections[source].get("fallback", {})))
            for source in SOURCES if "splits" in sections[source]}


def pinned_split(source: str, config: dict | None = None) -> str | None:
    """The split `pin` puts every candidate of a source in, with no calibration; None for a source `freeze` picks."""
    return (config or load())["sources"][source].get("split")


def probes(source: str, config: dict | None = None) -> bool:
    """Whether the source's runs ask for the handoff note (palimpsest_agent.PROBE)."""
    return (config or load())["sources"][source].get("probe", False)


def resumes(source: str, config: dict | None = None) -> bool:
    """Whether each step of the source's tasks continues the Pi session of the step before (Harbor's
    agent.resume_trajectory), as one user's requests do."""
    return (config or load())["sources"][source].get("resume", False)


def swe_rebench_order(config: dict | None = None) -> list[str]:
    source = (config or load())["sources"]["swe-rebench"]
    pool = (BENCH / source["pool"]).read_text(encoding="utf-8").split()
    return random.Random(source["seed"]).sample(sorted(pool), len(pool))


def candidates(source: str, config: dict | None = None) -> list[Task]:
    section = (config or load())["sources"][source]
    if source == "shellbench":
        return [Task(source, name, pass_rate) for name, pass_rate in section["candidates"].items()]
    if source == "automationbench":
        lines = (BENCH / section["candidates_file"]).read_text(encoding="utf-8").splitlines()
        return [Task(source, line.strip()) for line in lines if line.strip() and not line.startswith("#")]
    return [Task(source, name) for name in section["candidates"]]


class RegistryName(NamedTuple):
    dataset: str
    ref: str
    task_name: str


def registry_name(task: Task, config: dict | None = None) -> RegistryName:
    section = (config or load())["sources"][task.source]
    org = section["dataset"].split("/", 1)[0]
    return RegistryName(section["dataset"], section["ref"], f"{org}/{task.name}")


def harbor_target(task: Task, config: dict | None = None) -> dict:
    if task.local_dir is not None:
        if not task.local_dir.is_dir():
            raise FileNotFoundError(f"{task.key}: run `fetch` first ({task.local_dir})")
        return {"tasks": [{"path": task.local_dir.as_posix()}]}
    dataset, ref, name = registry_name(task, config)
    return {"datasets": [{"name": dataset, "ref": ref, "task_names": [name]}]}


def agent_timeout_sec(source: str, config: dict | None = None) -> float | None:
    return (config or load())["sources"][source].get("agent_timeout_sec")
