"""Every bench command a README documents parses as the `bench` command takes it."""

import re
import shlex
from pathlib import Path

import pytest

from pi_bench import cli
from pi_bench import extension
from pi_bench.extension import REPO

READMES = [REPO / "bench" / "README.md", *sorted(REPO.glob("extensions/*/bench/README.md"))]
FENCE = re.compile(r"```sh\n(.*?)```", re.S)


def commands(text: str) -> list[str]:
    """The lines of its sh blocks, less their comments, and the code spans of its prose."""
    blocks = [line.partition("  #")[0].strip() for block in FENCE.findall(text) for line in block.splitlines()]
    return blocks + re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.S))


def documented() -> list[tuple[Path, str, list[str]]]:
    """Each documented command that starts with a package, or with <package> for every package, its placeholders
    filled: a task key for <source:name>, x for any other."""
    out = []
    for readme in READMES:
        for command in commands(readme.read_text(encoding="utf-8")):
            filled = re.sub(r"<[^>]*>", "x", command.replace("<source:name>", "swe-rebench:t")).replace("...", "")
            package, *argv = shlex.split(filled) or [""]
            if command.startswith("<package> "):
                out += [(readme, name, argv) for name in extension.names()]
            elif package in extension.names() and argv:
                out.append((readme, package, argv))
    return out


def test_every_readme_documents_commands():
    assert {readme for readme, _, _ in documented()} == set(READMES)


@pytest.mark.parametrize("readme, package, argv", documented(),
                         ids=lambda value: value.parent.parent.name if isinstance(value, Path) else None)
def test_a_documented_command_parses(readme, package, argv):
    cli.parser(extension.load(package)).parse_args(argv)
