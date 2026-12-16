import json
import os
import subprocess
import tarfile

import pytest

import pack
from pack import PREFIX, WORKTREE


def files(path) -> dict[str, tuple[int, bytes]]:
    with tarfile.open(path) as archive:
        return {m.name: (m.mode, archive.extractfile(m).read()) for m in archive.getmembers() if m.isfile()}


def fixture_repo(tmp_path, monkeypatch, shipped: list[str]):
    """An empty repo that pack reads, with a git that ignores the machine's config: no signing, hooks or eol
    defaults."""
    repo = tmp_path / "repo"
    repo.mkdir()
    (tmp_path / "gitconfig").write_text("")
    isolated = {**os.environ, "GIT_CONFIG_GLOBAL": str(tmp_path / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}

    def git(*args) -> str:
        return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                              env=isolated).stdout.decode().strip()

    git("init", "-q")
    (repo / "package.json").write_bytes(json.dumps({"name": PREFIX, "files": shipped}).encode() + b"\n")
    monkeypatch.setattr(pack, "REPO", repo)
    return repo, git


def commit(git) -> None:
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")


def write(repo, files: dict[str, bytes]) -> None:
    for path, data in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_bytes(data)


SHIPPED = {"src/index.ts": b"export {};\n", "bin/tool": b"#!/bin/sh\n", "bin/tool.ps1": b"node tool\n",
           "test/index.test.ts": b"test\n", "docs/how-it-works.md": b"# how\n"}


@pytest.mark.parametrize("ref", ["HEAD", WORKTREE])
def test_pack_keeps_the_npm_files_and_their_committed_modes(ref, tmp_path, monkeypatch):
    repo, git = fixture_repo(tmp_path, monkeypatch, ["bin", "src"])
    write(repo, SHIPPED)
    (repo / "bin" / "tool").chmod(0o755)  # Linux: core.filemode is true and a commit takes the bit from disk
    git("add", "-A")
    git("update-index", "--chmod=+x", "bin/tool")  # Windows: core.filemode is false and the index alone holds the bit
    commit(git)
    package = pack.pack(ref, tmp_path / "out")
    packed = files(package.path)
    assert sorted(packed) == [f"{PREFIX}/{path}" for path in ("bin/tool", "bin/tool.ps1", "package.json",
                                                              "src/index.ts")]
    assert packed[f"{PREFIX}/bin/tool"][0] == 0o755
    assert packed[f"{PREFIX}/bin/tool.ps1"][0] == 0o644
    assert package.commit == git("rev-parse", "HEAD") and package.tree == git("rev-parse", "HEAD^{tree}")
    assert package.path.name == f"{PREFIX}-{package.sha256[:16]}.tar"


def test_pack_is_deterministic(tmp_path, monkeypatch):
    repo, git = fixture_repo(tmp_path, monkeypatch, ["src"])
    write(repo, SHIPPED)
    git("add", "-A")
    commit(git)
    assert pack.pack("HEAD", tmp_path / "a").sha256 == pack.pack(WORKTREE, tmp_path / "b").sha256


def test_before_the_first_commit_the_worktree_packs_the_tree_a_commit_would_hold(tmp_path, monkeypatch):
    repo, git = fixture_repo(tmp_path, monkeypatch, ["src"])
    write(repo, SHIPPED)
    package = pack.pack(WORKTREE, tmp_path / "out")
    assert package.commit is None
    assert sorted(files(package.path)) == [f"{PREFIX}/package.json", f"{PREFIX}/src/index.ts"]
    assert not (repo / ".git" / "index").exists()
    git("add", "-A", "--", "package.json", "src")
    commit(git)
    assert package.tree == git("rev-parse", "HEAD^{tree}")


@pytest.mark.parametrize("ref", ["HEAD", "main", "no-such-ref"])
def test_before_the_first_commit_a_git_ref_is_refused(ref, tmp_path, monkeypatch):
    repo, _ = fixture_repo(tmp_path, monkeypatch, ["src"])
    write(repo, SHIPPED)
    with pytest.raises(ValueError, match=f"^{ref}: not a commit; a git ref needs one, and only `worktree` packs"):
        pack.pack(ref, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_the_worktree_packs_as_a_commit_of_it_would_hold_it(tmp_path, monkeypatch):
    repo, git = fixture_repo(tmp_path, monkeypatch, ["bin", "src"])
    git("config", "core.autocrlf", "true")  # files on disk get CRLF; git stores LF
    git("config", "core.filemode", "false")  # as on Windows: modes come from the index alone
    write(repo, {"bin/tool": b"#!/bin/sh\nexec node \"$0.js\"\n", "src/index.ts": b"export const a = 1;\n",
                 "src/edited.ts": b"// before\n"})
    git("add", "-A")
    git("update-index", "--chmod=+x", "bin/tool")
    commit(git)
    for path in ("package.json", "bin/tool", "src/index.ts", "src/edited.ts"):
        (repo / path).unlink()
    git("checkout", "--", ".")
    assert b"\r\n" in (repo / "src" / "index.ts").read_bytes()
    write(repo, {"src/edited.ts": b"// after\r\n", "src/new.ts": b"export {};\r\n"})
    index = (repo / ".git" / "index").read_bytes()

    head = files(pack.pack("HEAD", tmp_path / "out").path)
    worktree = files(pack.pack(WORKTREE, tmp_path / "out").path)

    for name in ("package.json", "bin/tool", "src/index.ts"):
        assert worktree[f"{PREFIX}/{name}"] == head[f"{PREFIX}/{name}"]
    assert worktree[f"{PREFIX}/bin/tool"][0] == 0o755
    assert worktree[f"{PREFIX}/src/edited.ts"] == (0o644, b"// after\n")
    assert worktree[f"{PREFIX}/src/new.ts"] == (0o644, b"export {};\n")
    assert (repo / ".git" / "index").read_bytes() == index


def test_the_worktree_packs_a_same_size_edit_whose_mtime_matches_the_index(tmp_path, monkeypatch):
    repo, git = fixture_repo(tmp_path, monkeypatch, ["src"])
    edited = repo / "src" / "edited.ts"
    write(repo, {"src/edited.ts": b"// before\n"})
    git("add", "-A")
    commit(git)
    # An edit made in the second git wrote the index: same size, same mtime as the index records for the file.
    stamp = 1_000_000_000
    os.utime(edited, (stamp, stamp))
    git("update-index", "--refresh")
    edited.write_bytes(b"// after!\n")
    os.utime(edited, (stamp, stamp))
    os.utime(repo / ".git" / "index", (stamp, stamp))

    assert files(pack.pack(WORKTREE, tmp_path / "out").path)[f"{PREFIX}/src/edited.ts"] == (0o644, b"// after!\n")
