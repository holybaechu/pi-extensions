import tarfile

import pytest

from pi_bench import pack
from pi_bench.pack import WORKTREE

NAME = "pi-shellmode"


@pytest.mark.parametrize("ref", ["2a18d4d", WORKTREE])
def test_pack_keeps_the_npm_files(ref, tmp_path):
    package = pack.pack(ref, tmp_path, NAME)
    with tarfile.open(package.path) as archive:
        members = {member.name: member for member in archive.getmembers()}
    assert "pi-shellmode/package.json" in members
    assert "pi-shellmode/src/index.ts" in members
    assert not any(name.startswith(("pi-shellmode/test/", "pi-shellmode/docs/")) for name in members)
    assert len(package.commit) == 40


def test_pack_keeps_a_committed_shim_exec_bit(tmp_path):
    with tarfile.open(pack.pack("2a18d4d", tmp_path, NAME).path) as archive:
        members = {member.name: member for member in archive.getmembers()}
    assert members["pi-shellmode/bin/tool"].mode == 0o755
    assert members["pi-shellmode/bin/tool.ps1"].mode == 0o644


def test_pack_of_a_ref_is_deterministic(tmp_path):
    assert pack.pack("2a18d4d", tmp_path / "a", NAME).sha256 == pack.pack("2a18d4d", tmp_path / "b", NAME).sha256


def test_the_last_commit_of_shellmode_s_own_repo_packs_as_the_merge_into_the_monorepo_does(tmp_path):
    assert pack.pack("086ab77", tmp_path / "own", NAME).sha256 == pack.pack("121588a", tmp_path / "merge", NAME).sha256
