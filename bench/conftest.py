import dataclasses
import json
import os
import subprocess
from pathlib import Path

import pytest


collect_ignore_glob = ["cache/*", "jobs/*", "runs/*", "automationbench/*", "errands/*"]


class GitRepo:
    """A git repo in a temp dir, with a git that ignores the machine's config: no signing, hooks or eol defaults."""

    def __init__(self, root: Path, config: Path):
        self.root = root
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1"}
        root.mkdir(parents=True)
        config.write_text("")
        self.git("init", "-q")

    def git(self, *args: str) -> str:
        return (
            subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True, env=self.env)
            .stdout.decode()
            .strip()
        )

    def write(self, files: dict[str, bytes]) -> None:
        for path, data in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_bytes(data)

    def package(self, name: str, shipped: list[str], files: dict[str, bytes], at: str | None = None) -> None:
        """Write a package's package.json with its npm `files`, and its files, at extensions/<name>/ or at `at`."""
        base = f"extensions/{name}/" if at is None else at
        self.write(
            {
                f"{base}{path}": data
                for path, data in {
                    "package.json": json.dumps({"name": name, "files": shipped}).encode() + b"\n",
                    **files,
                }.items()
            }
        )

    def commit(self, message: str = "base") -> str:
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
        return self.git("rev-parse", "HEAD")


@pytest.fixture
def monorepo(tmp_path, monkeypatch) -> GitRepo:
    """An empty repo that pack runs git in, as it runs git in the monorepo root."""
    from pi_bench import pack

    repo = GitRepo(tmp_path / "repo", tmp_path / "gitconfig")
    monkeypatch.setattr(pack, "REPO", repo.root)
    return repo


@pytest.fixture
def shellmode(tmp_path, monkeypatch):
    """pi-shellmode's package as the CLI and supervisor load it by name: its own suite.toml, and its runs, jobs,
    results and frozen.json under tmp_path/bench. A test may change its suite dict in place."""
    from pi_bench import extension

    load = extension.load
    package = dataclasses.replace(load("pi-shellmode"), bench=tmp_path / "bench")
    monkeypatch.setattr(extension, "load", lambda name: package if name == package.name else load(name))
    return package
