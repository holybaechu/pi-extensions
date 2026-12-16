from __future__ import annotations

import functools
import json
import os
import re
import subprocess
import sys
import tomllib
from datetime import datetime
from pathlib import Path

from pi_bench import suite
from pi_bench.extension import HARNESS
from pi_bench.suite import Task

HARBOR_TASK_PACKAGES = Path("~/.cache/harbor/tasks/packages").expanduser()
# Host env names that must never reach Harbor: its Pi agent forwards provider keys into the container.
SECRET_ENV = re.compile(r"^(ANTHROPIC_|CLAUDE_|OPENAI_|AGENT_JUDGE_)")


def harbor_exe() -> str:
    scripts = Path(sys.executable).parent
    return str(scripts / ("harbor.exe" if os.name == "nt" else "harbor"))


def harbor_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {name: value for name, value in os.environ.items() if not SECRET_ENV.match(name)}
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(HARNESS)
    env.update(extra or {})
    return env


def write_job(config: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return path


def job_command(config_path: Path) -> list[str]:
    return [harbor_exe(), "run", "-c", str(config_path), "-y", "-q"]


def run_job(config: dict, config_path: Path, env: dict[str, str] | None = None) -> int:
    write_job(config, config_path)
    return subprocess.run(job_command(config_path), env=harbor_env(env), cwd=HARNESS).returncode


def trial_dirs(job_dir: Path) -> list[Path]:
    return sorted(path.parent for path in job_dir.glob("*/result.json"))


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def seconds(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    parse = lambda value: datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (parse(end) - parse(start)).total_seconds()


def steps(result: dict) -> list[dict]:
    """A multi-step trial's step results in step order; none for a trial of one step."""
    return result.get("step_results") or []


def agent_seconds(result: dict) -> float | None:
    """The agent's time, over every step of a multi-step trial."""
    spans = [step.get("agent_execution") or {} for step in steps(result)] or [result.get("agent_execution") or {}]
    times = [time for span in spans if (time := seconds(span.get("started_at"), span.get("finished_at"))) is not None]
    return sum(times) if times else None


def agent_contexts(result: dict) -> list[dict]:
    """The AgentContext of each agent run: a multi-step trial records one per step and none on the trial."""
    return [
        context
        for context in [result.get("agent_result"), *(step.get("agent_result") for step in steps(result))]
        if context
    ]


def exception_info(result: dict) -> dict:
    """The trial's exception, else its last step's: a multi-step trial records a step's failure on the step."""
    return (
        result.get("exception_info")
        or next((step["exception_info"] for step in reversed(steps(result)) if step.get("exception_info")), None)
        or {}
    )


def agent_dirs(trial: Path, result: dict) -> list[Path]:
    """The agent's log dirs in the order its runs wrote them. A multi-step trial moves each step's under steps/."""
    return [trial / "steps" / step["step_name"] / "agent" for step in steps(result)] or [trial / "agent"]


def sessions(trial: Path, result: dict) -> list[Path]:
    """Pi's session files, each once. A step that continues the session keeps a copy of the whole file so far, so the
    last step's copy is the whole session."""
    latest = {
        path.name: path
        for directory in agent_dirs(trial, result)
        for path in (directory / "pi" / "sessions").glob("*.jsonl")
    }
    return [latest[name] for name in sorted(latest)]


def trial_task_digest(trial: Path) -> str | None:
    return ((read_json(trial / "lock.json") or {}).get("task") or {}).get("digest")


def task_dir(task: Task, config: dict, digest: str | None = None) -> Path | None:
    """The task's files: the fetched copy, or Harbor's download of the registry task with this digest. The package's
    suite.toml names a registry task's dataset.

    Harbor keeps each version of a registry task under its digest. With no digest, the only version
    cached; None when there is none or more than one.
    """
    if task.local_dir is not None:
        return task.local_dir
    versions = HARBOR_TASK_PACKAGES / suite.registry_name(task, config).task_name
    if digest is not None:
        directory = versions / digest.removeprefix("sha256:")
        return directory if (directory / "task.toml").is_file() else None
    matches = list(versions.glob("*/task.toml"))
    return matches[0].parent if len(matches) == 1 else None


@functools.cache
def dataset_digests(dataset: str, ref: str) -> dict[str, str]:
    """Each task's digest in the dataset version at ref, by org/name, as Harbor's registry lists it."""
    import asyncio

    from harbor.registry.client.package import PackageDatasetClient

    metadata = asyncio.run(PackageDatasetClient().get_dataset_metadata(f"{dataset}@{ref}"))
    return {task_id.get_name(): task_id.ref for task_id in metadata.task_ids}


def registry_task_digest(task: Task, config: dict) -> str | None:
    """The digest of the version suite.toml's dataset ref holds, which every run of the task gets."""
    dataset, ref, name = suite.registry_name(task, config)
    return dataset_digests(dataset, ref).get(name)


def task_digest(task: Task, config: dict, digest: str | None = None) -> str | None:
    """The digest Harbor writes for the task in lock.json: a hash of the task dir's content."""
    from harbor.publisher.packager import Packager

    directory = task_dir(task, config, digest)
    return "sha256:" + Packager.compute_content_hash(directory)[0] if directory else None


def dockerfile_image(text: str) -> str | None:
    for line in text.splitlines():
        words = line.split()
        if words and words[0].upper() == "FROM":
            return next((word for word in words[1:] if not word.startswith("--")), None)
    return None


def task_image(task: Task, config: dict, digest: str | None = None) -> str | None:
    directory = task_dir(task, config, digest)
    if directory is None:
        return None
    config = tomllib.loads((directory / "task.toml").read_text(encoding="utf-8"))
    if image := config.get("environment", {}).get("docker_image"):
        return image
    dockerfile = directory / "environment" / "Dockerfile"
    return dockerfile_image(dockerfile.read_text(encoding="utf-8")) if dockerfile.is_file() else None


def repository(image: str) -> str:
    name = image.split("@", 1)[0]
    slash = name.rfind("/")
    colon = name.rfind(":")
    return name[:colon] if colon > slash else name


def docker(*args: str) -> str | None:
    result = subprocess.run(["docker", *args], capture_output=True, text=True, errors="replace")
    return result.stdout.strip() if result.returncode == 0 else None


def image_size_mb(image: str) -> float | None:
    """The image's compressed linux/amd64 size in the registry, the download a cold run pays.

    Harbor builds each task's image from its Dockerfile and removes it afterwards, so the local
    store is no guide.
    """
    out = docker("buildx", "imagetools", "inspect", image, "--raw")
    manifest = json.loads(out) if out else {}
    if "manifests" in manifest:
        entry = next(
            (
                m
                for m in manifest["manifests"]
                if (m.get("platform") or {}).get("architecture") == "amd64"
                and (m.get("platform") or {}).get("os") == "linux"
            ),
            None,
        )
        out = (
            docker("buildx", "imagetools", "inspect", f"{repository(image)}@{entry['digest']}", "--raw")
            if entry
            else None
        )
        manifest = json.loads(out) if out else {}
    layers = manifest.get("layers")
    return round(sum(layer["size"] for layer in layers) / 1e6) if layers else None


def image_digest(image: str) -> str | None:
    if "@sha256:" in image:
        return image.split("@", 1)[1]
    out = docker("buildx", "imagetools", "inspect", image, "--format", "{{json .Manifest}}")
    return json.loads(out).get("digest") if out else None
