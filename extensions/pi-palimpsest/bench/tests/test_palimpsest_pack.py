import tarfile

from pi_bench import pack
from pi_bench.pack import WORKTREE

NAME = "pi-palimpsest"


def test_the_last_commit_of_palimpsest_s_own_repo_packs_as_the_merge_into_the_monorepo_does(tmp_path):
    assert pack.pack("1c81b60", tmp_path / "own", NAME).sha256 == pack.pack("121588a", tmp_path / "merge", NAME).sha256


def test_the_worktree_packs_palimpsest_s_npm_files(tmp_path):
    with tarfile.open(pack.pack(WORKTREE, tmp_path, NAME).path) as archive:
        names = {member.name for member in archive.getmembers()}
    assert {"pi-palimpsest/package.json", "pi-palimpsest/src/index.ts"} <= names
    assert not any(name.startswith(("pi-palimpsest/test/", "pi-palimpsest/bench/")) for name in names)
