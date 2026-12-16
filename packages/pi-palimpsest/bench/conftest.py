import dataclasses
import sys
from pathlib import Path

import pytest

# This package's bench module, and the shared harness it plugs into.
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[3] / "bench")]

collect_ignore_glob = ["jobs/*", "runs/*", "results/*", "smoke/*"]


@pytest.fixture
def palimpsest(tmp_path, monkeypatch):
    """pi-palimpsest's package as the CLI loads it by name: its own suite.toml, and its runs, jobs, results and
    frozen.json under tmp_path/bench."""
    import extension

    load = extension.load
    package = dataclasses.replace(load("pi-palimpsest"), bench=tmp_path / "bench")
    monkeypatch.setattr(extension, "load", lambda name: package if name == package.name else load(name))
    return package
