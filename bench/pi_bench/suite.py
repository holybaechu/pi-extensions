from __future__ import annotations

import json
import random
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import NamedTuple

from pi_bench.extension import HARNESS

CACHE = HARNESS / "cache"
SHELLBENCH_TASKS = CACHE / "shellbench" / "tasks"
AUTOMATIONBENCH_TASKS = HARNESS / "automationbench" / "cache" / "tasks"
ERRANDS_TASKS = HARNESS / "errands"
LOCAL_TASKS = {"shellbench": SHELLBENCH_TASKS, "automationbench": AUTOMATIONBENCH_TASKS, "errands": ERRANDS_TASKS}
# AutomationBench's tool schemas: upstream's mark every parameter required, plain only those with no default.
# generate.py writes each task in both; other sources have one kind.
UPSTREAM, PLAIN = "upstream", "plain"
PLAIN_TASKS = {"automationbench": AUTOMATIONBENCH_TASKS.with_name("tasks-plain")}
TOOLS_FILE = "environment/zapier/task.json"
# Every task source the harness knows. A package's suite.toml configures the ones it runs.
SOURCES = ("swe-rebench", "shellbench", "automationbench", "terminal-bench", "terminal-bench-science", "errands")
SPLITS = ("dev", "heldout", "long", "long-dev", "confirm", "errands", "fresh")


@dataclass(frozen=True)
class Task:
    source: str
    name: str
    published_pass_rate: float | None = None
    tool_schemas: str = UPSTREAM

    @property
    def key(self) -> str:
        return f"{self.source}:{self.name}"

    @property
    def local_dir(self) -> Path | None:
        root = PLAIN_TASKS.get(self.source) if self.tool_schemas == PLAIN else None
        root = root or LOCAL_TASKS.get(self.source)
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


def plain_required(parameters: dict) -> list[str]:
    """The parameters a plain schema requires, read off upstream's schema: those it gives no default and no null type."""
    properties = parameters.get("properties") or {}
    return [
        name
        for name in parameters.get("required") or []
        if "default" not in properties.get(name, {})
        and not any(branch.get("type") == "null" for branch in properties.get(name, {}).get("anyOf") or [])
    ]


def plain_drift(task: Task) -> list[str]:
    """How a task's plain build differs from its upstream one other than in requiring only the parameters with no
    default."""
    if task.source not in PLAIN_TASKS:
        return []
    upstream, plain = replace(task, tool_schemas=UPSTREAM).local_dir, replace(task, tool_schemas=PLAIN).local_dir
    files = {
        root: {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
        for root in (upstream, plain)
    }
    problems = [f"{task.name}: {name} is in one build only" for name in sorted(files[upstream] ^ files[plain])]
    for name in sorted(files[upstream] & files[plain]):
        ours, theirs = (upstream / name).read_bytes(), (plain / name).read_bytes()
        if name == TOOLS_FILE:
            ours, theirs = json.loads(ours), json.loads(theirs)
            # generate.py reads the defaults off each tool's signature, so this checks it against upstream's schema.
            expected = [plain_required(tool["parameters"]) for tool in ours["tools"]]
            required = [
                [tool["parameters"].pop("required", None) or [] for tool in config["tools"]]
                for config in (ours, theirs)
            ]
            if required[1] != expected:
                problems.append(
                    f"{task.name}: {name} does not require exactly the parameters upstream gives no default"
                )
            # As text, so the order the model reads the tools and their parameters in counts too.
            ours, theirs = json.dumps(ours), json.dumps(theirs)
        if ours != theirs:
            problems.append(f"{task.name}: {name} differs beyond the required parameters")
    return problems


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


def sources(config: dict) -> list[str]:
    """The sources a package's suite.toml configures, in the harness's order."""
    return [source for source in SOURCES if source in config["sources"]]


def selections(config: dict) -> dict[str, Selection]:
    """How `freeze` picks each calibrated source's tasks. A pinned source has none."""
    sections = config["sources"]
    return {
        source: Selection(
            dict(sections[source]["splits"]),
            sections[source].get("max_agent_sec"),
            sections[source].get("max_cost_usd"),
            sections[source].get("min_peak_prompt_tokens"),
            dict(sections[source].get("floors", {})),
            dict(sections[source].get("fallback", {})),
        )
        for source in sources(config)
        if "splits" in sections[source]
    }


def pinned_split(source: str, config: dict) -> str | None:
    """The split `pin` puts every candidate of a source in, with no calibration; None for a source `freeze` picks."""
    return config["sources"][source].get("split")


def handoffs(source: str, config: dict) -> bool:
    """Whether the source's runs ask for the handoff note (pi_agent.HANDOFF_REQUEST)."""
    return config["sources"][source].get("handoff", False)


def resumes(source: str, config: dict) -> bool:
    """Whether each step of the source's tasks continues the Pi session of the step before (Harbor's
    agent.resume_trajectory), as one user's requests do."""
    return config["sources"][source].get("resume", False)


def swe_rebench_order(config: dict) -> list[str]:
    source = config["sources"]["swe-rebench"]
    pool = (HARNESS / source["pool"]).read_text(encoding="utf-8").split()
    return random.Random(source["seed"]).sample(sorted(pool), len(pool))


def task_names(path: Path) -> list[str]:
    """A task list file's names: one per line, # comments skipped."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def candidates(source: str, config: dict) -> list[Task]:
    section = config["sources"][source]
    if source == "shellbench":
        return [Task(source, name, pass_rate) for name, pass_rate in section["candidates"].items()]
    if source == "automationbench":
        return [Task(source, name) for name in task_names(HARNESS / section["candidates_file"])]
    return [Task(source, name) for name in section["candidates"]]


def confirm(source: str, config: dict) -> list[Task]:
    """Tasks for a confirmation run, chosen by the source's confirm rule, which reads no model run."""
    section = config["sources"][source]
    if "confirm_file" in section:
        return [Task(source, name) for name in task_names(HARNESS / section["confirm_file"])]
    return [Task(source, name) for name in section.get("confirm", [])]


class RegistryName(NamedTuple):
    dataset: str
    ref: str
    task_name: str


def registry_name(task: Task, config: dict) -> RegistryName:
    section = config["sources"][task.source]
    org = section["dataset"].split("/", 1)[0]
    return RegistryName(section["dataset"], section["ref"], f"{org}/{task.name}")


def harbor_target(task: Task, config: dict) -> dict:
    if task.local_dir is not None:
        if not task.local_dir.is_dir():
            raise FileNotFoundError(f"{task.key}: run `fetch` first ({task.local_dir})")
        return {"tasks": [{"path": task.local_dir.as_posix()}]}
    dataset, ref, name = registry_name(task, config)
    return {"datasets": [{"name": dataset, "ref": ref, "task_names": [name]}]}


def verifier(source: str, config: dict) -> dict:
    """Harbor's job-level verifier config for the source's tasks: its own verifier class, or Harbor's."""
    import_path = config["sources"][source].get("verifier")
    return {"import_path": import_path} if import_path else {}


def agent_timeout_sec(source: str, config: dict) -> float | None:
    return config["sources"][source].get("agent_timeout_sec")
