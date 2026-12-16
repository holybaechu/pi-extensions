import dataclasses
import sys
from pathlib import Path

import pytest

# This package's bench module, which its tests import by name.
sys.path.insert(0, str(Path(__file__).parent))

collect_ignore_glob = ["jobs/*", "runs/*", "results/*", "smoke/*"]


@pytest.fixture
def palimpsest(tmp_path, monkeypatch):
    """pi-palimpsest's package as the CLI loads it by name: its own suite.toml, and its runs, jobs, results and
    frozen.json under tmp_path/bench."""
    from pi_bench import extension

    load = extension.load
    package = dataclasses.replace(load("pi-palimpsest"), bench=tmp_path / "bench")
    monkeypatch.setattr(extension, "load", lambda name: package if name == package.name else load(name))
    return package
