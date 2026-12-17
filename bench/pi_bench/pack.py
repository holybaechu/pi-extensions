"""Pack an extension as npm would publish it, from a git ref or the working tree.

The tar holds package.json plus the package's npm `files`, under `<name>/`, with the modes git records.
Windows drops exec bits on disk and `npm pack` there drops them too, so modes come from git. The working
tree is packed as a commit of it would hold it, so its bytes match a ref's: with core.autocrlf the files on
disk have CRLF line endings that git stores as LF.

Git runs at the monorepo root. A package lives at extensions/<name>/ now, at packages/<name>/ from the
monorepo's start until that move, and at the root of its own repo's commits before that, so a ref of any of them packs.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pi_bench import extension

REPO = extension.REPO
EXTENSIONS = extension.EXTENSIONS
LEGACY_EXTENSIONS = "packages"  # where the extensions lived before extensions/
LIBS = "libs"  # workspace libraries an extension depends on, one dir each, named without the npm scope
WORKTREE = "worktree"


@dataclass(frozen=True)
class Package:
    ref: str
    commit: str
    tree: str  # the package's own tree: its dir at the commit, or in the worktree as a commit would hold it
    path: Path
    sha256: str


def git(*args: str, env: dict[str, str] | None = None) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, env=env).stdout


def _git_quiet(*args: str) -> str | None:
    found = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True)
    return found.stdout.decode().strip() if found.returncode == 0 else None


def resolve(ref: str) -> str:
    """The commit a ref names; for the worktree, HEAD's. Refuses a ref that names none."""
    if (
        commit := _git_quiet("rev-parse", "--verify", "--quiet", f"{'HEAD' if ref == WORKTREE else ref}^{{commit}}")
    ) is None:
        raise ValueError(f"{ref}: not a commit")
    return commit


def package_tree(commit: str, name: str) -> str:
    """The tree holding the package: extensions/<name>/ or, before that move, packages/<name>/; the repo root before
    either."""
    for base in (EXTENSIONS, LEGACY_EXTENSIONS):
        if (nested := _git_quiet("rev-parse", "--verify", "--quiet", f"{commit}:{base}/{name}")) is not None:
            return nested
    if json.loads(_git_quiet("show", f"{commit}:package.json") or "{}").get("name") == name:
        return git("rev-parse", f"{commit}^{{tree}}").decode().strip()
    raise ValueError(f"{commit}: holds {name} at none of {EXTENSIONS}/{name}, {LEGACY_EXTENSIONS}/{name} or the root")


def _entries_at(tree: str, files: list[str] | None = None) -> list[tuple[str, int, bytes]]:
    if files is None:
        files = json.loads(git("show", f"{tree}:package.json"))["files"]
    listing = git("ls-tree", "-r", "-z", tree, "--", "package.json", *files).split(b"\0")
    entries = []
    for line in filter(None, listing):
        meta, path = line.decode().split("\t", 1)
        mode, kind, _ = meta.split()
        if kind == "blob":
            entries.append((path, int(mode, 8) & 0o777, git("show", f"{tree}:{path}")))
    if not any(path == "package.json" for path, _, _ in entries):
        raise ValueError(f"tree {tree}: the pack would hold no package.json")
    return entries


def _worktree_tree(base: str, shipped: list[str] | None = None) -> str:
    """The package's tree a commit of its files would hold now, untracked files included.

    `git add -A` into a copy of the index applies clean filters and line endings as a commit does, and
    keeps the modes the index records. The real index is never touched. The copy keeps its mtime, so git still
    rehashes a file edited in the second the index was written, rather than trust its unchanged size.
    """
    if shipped is None:
        shipped = json.loads((REPO / base / "package.json").read_text(encoding="utf-8"))["files"]
    files = [f"{base}/{path}" for path in ["package.json", *shipped]]
    index = Path(git("rev-parse", "--path-format=absolute", "--git-path", "index").decode().strip())
    with tempfile.TemporaryDirectory() as scratch:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(scratch) / "index")}
        if index.is_file():
            shutil.copy2(index, env["GIT_INDEX_FILE"])
        # `git add` fails on an ignored path such as dist/, so name only tracked files and untracked ones git does not ignore.
        present = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *files, env=env).split(
            b"\0"
        )
        git("add", "-A", "--", *(path.decode() for path in present if path), env=env)
        root = git("write-tree", env=env).decode().strip()
    return git("rev-parse", f"{root}:{base}").decode().strip()


def _tar(name: str, entries: list[tuple[str, int, bytes]]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.PAX_FORMAT) as archive:
        directories = sorted({Path(path).parent.as_posix() for path, _, _ in entries} - {"."})
        for directory in [""] + directories:
            info = tarfile.TarInfo(f"{name}/{directory}".rstrip("/"))
            info.type, info.mode = tarfile.DIRTYPE, 0o755
            archive.addfile(info)
        for path, mode, data in sorted(entries):
            info = tarfile.TarInfo(f"{name}/{path}")
            info.size, info.mode = len(data), mode
            archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


# A workspace library ships its built dist/, which git does not hold. Its package.json exports src/ in the
# repo, and Pi loads TypeScript, so the pack carries the library's source in its place.
LIB_FILES = ["src"]


def _workspace_deps(tree: str, ref: str, commit: str, seen: set[str]) -> list[tuple[str, int, bytes]]:
    """The workspace libraries the package depends on, transitively, under node_modules/ as npm install puts them."""
    deps = json.loads(git("show", f"{tree}:package.json")).get("dependencies", {})
    entries = []
    for dep, spec in sorted(deps.items()):
        if not spec.startswith("workspace:") or dep in seen:
            continue
        seen.add(dep)
        base = f"{LIBS}/{dep.rsplit('/', 1)[-1]}"
        if ref == WORKTREE:
            lib = _worktree_tree(base, LIB_FILES)
        elif (lib := _git_quiet("rev-parse", "--verify", "--quiet", f"{commit}:{base}")) is None:
            raise ValueError(f"{commit}: depends on {dep} but holds no {base}")
        entries += [(f"node_modules/{dep}/{path}", mode, data) for path, mode, data in _entries_at(lib, LIB_FILES)]
        entries += _workspace_deps(lib, ref, commit, seen)  # hoisted beside it, as npm installs it
    return entries


def pack(ref: str, out_dir: Path, name: str) -> Package:
    commit = resolve(ref)
    tree = _worktree_tree(f"{EXTENSIONS}/{name}") if ref == WORKTREE else package_tree(commit, name)
    data = _tar(name, _entries_at(tree) + _workspace_deps(tree, ref, commit, set()))
    digest = hashlib.sha256(data).hexdigest()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}-{digest[:16]}.tar"
    if not path.exists():
        path.write_bytes(data)
    return Package(ref=ref, commit=commit, tree=tree, path=path, sha256=digest)
