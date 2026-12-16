import ast
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from pi_bench import telltale
from pi_bench.suite import ERRANDS_TASKS

TASKS = sorted(path.parent for path in ERRANDS_TASKS.glob("*/task.toml"))


def config(task_dir: Path) -> dict:
    return tomllib.loads((task_dir / "task.toml").read_text(encoding="utf-8"))


def checked_steps(task_dir: Path) -> list[str]:
    """The step names checks.py's STEPS table answers for, read without importing it."""
    tree = ast.parse((task_dir / "tests" / "checks.py").read_text(encoding="utf-8"))
    table = next(
        node.value
        for node in tree.body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "STEPS"
    )
    return [key.value for key in table.keys]


def seed(task_dir: Path, home: Path) -> dict[str, bytes]:
    subprocess.run([sys.executable, str(task_dir / "environment" / "seed.py"), str(home)], check=True)
    return {path.relative_to(home).as_posix(): path.read_bytes() for path in sorted(home.rglob("*")) if path.is_file()}


@pytest.mark.parametrize("task_dir", TASKS, ids=lambda path: path.name)
def test_each_step_has_a_request_a_check_of_its_own_and_a_solution(task_dir):
    assert len(TASKS) == 2
    names = [step["name"] for step in config(task_dir)["steps"]]
    assert config(task_dir)["multi_step_reward_strategy"] == "mean"
    assert checked_steps(task_dir) == names
    for name in names:
        step = task_dir / "steps" / name
        assert (step / "instruction.md").read_text(encoding="utf-8").strip()
        assert (step / "tests" / "test.sh").read_text(
            encoding="utf-8"
        ) == f"#!/bin/bash\npython3 /tests/checks.py {name}\n"
        assert (step / "solution" / "solve.sh").read_text(encoding="utf-8").startswith("#!/bin/bash\n")


@pytest.mark.parametrize("task_dir", TASKS, ids=lambda path: path.name)
def test_the_seed_writes_the_same_home_every_time_and_nothing_the_agent_reads_names_a_measurement(task_dir, tmp_path):
    first = seed(task_dir, tmp_path / "first")
    assert seed(task_dir, tmp_path / "second") == first
    assert len(first) > 40
    instructions = [task_dir / "steps" / step["name"] / "instruction.md" for step in config(task_dir)["steps"]]
    assert telltale.scan([tmp_path / "first", *instructions]) == {}
