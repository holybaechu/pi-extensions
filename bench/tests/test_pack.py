import json
import os
import tarfile

import pytest
from pi_bench import pack
from pi_bench.pack import WORKTREE

NAME = "pi-shellmode"


def files(path) -> dict[str, tuple[int, bytes]]:
    with tarfile.open(path) as archive:
        return {m.name: (m.mode, archive.extractfile(m).read()) for m in archive.getmembers() if m.isfile()}


SHIPPED = {
    "src/index.ts": b"export {};\n",
    "bin/tool": b"#!/bin/sh\n",
    "bin/tool.ps1": b"node tool\n",
    "test/index.test.ts": b"test\n",
    "docs/how-it-works.md": b"# how\n",
}


@pytest.mark.parametrize("ref", ["HEAD", WORKTREE])
def test_pack_keeps_the_npm_files_and_their_committed_modes(ref, monorepo, tmp_path):
    base = f"extensions/{NAME}"
    monorepo.package(NAME, ["bin", "src"], SHIPPED)
    (monorepo.root / base / "bin" / "tool").chmod(
        0o755
    )  # Linux: core.filemode is true and a commit takes the bit from disk
    monorepo.git("add", "-A")
    monorepo.git("update-index", "--chmod=+x", f"{base}/bin/tool")  # Windows: the index alone holds the bit
    commit = monorepo.commit()
    package = pack.pack(ref, tmp_path / "out", NAME)
    packed = files(package.path)
    assert sorted(packed) == [f"{NAME}/{path}" for path in ("bin/tool", "bin/tool.ps1", "package.json", "src/index.ts")]
    assert packed[f"{NAME}/bin/tool"][0] == 0o755
    assert packed[f"{NAME}/bin/tool.ps1"][0] == 0o644
    assert package.commit == commit and package.tree == monorepo.git("rev-parse", f"HEAD:{base}")
    assert package.path.name == f"{NAME}-{package.sha256[:16]}.tar"


def test_pack_is_deterministic(monorepo, tmp_path):
    monorepo.package(NAME, ["src"], SHIPPED)
    monorepo.commit()
    assert pack.pack("HEAD", tmp_path / "a", NAME).sha256 == pack.pack(WORKTREE, tmp_path / "b", NAME).sha256


def test_a_package_packs_the_same_before_and_after_each_move(monorepo, tmp_path):
    """From its own repo into packages/, then into extensions/."""
    shipped = {"src/index.ts": b"export {};\n", "test/index.test.ts": b"test\n"}
    monorepo.package(NAME, ["src"], shipped, at="")
    own = monorepo.commit("its own repo")
    monorepo.git("rm", "-rq", ".")
    monorepo.package(NAME, ["src"], shipped, at=f"packages/{NAME}/")
    monorepo.package("pi-other", ["src"], {"src/other.ts": b"export {};\n"}, at="packages/pi-other/")
    packages = monorepo.commit("the move into packages/")
    monorepo.git("mv", "packages", "extensions")
    extensions = monorepo.commit("the move into extensions/")

    packed = [pack.pack(ref, tmp_path / ref, NAME) for ref in (own, packages, extensions, WORKTREE)]
    assert len({package.sha256 for package in packed}) == 1
    assert len({package.tree for package in packed}) == 1
    assert sorted(files(packed[0].path)) == ["pi-shellmode/package.json", "pi-shellmode/src/index.ts"]


def test_a_ref_that_holds_no_such_package_is_refused(monorepo, tmp_path):
    monorepo.package("pi-other", ["src"], {"src/index.ts": b"export {};\n"}, at="")
    root = monorepo.commit()
    with pytest.raises(ValueError, match="at none of extensions/pi-shellmode, packages/pi-shellmode or the root"):
        pack.pack(root, tmp_path, NAME)
    with pytest.raises(ValueError, match="not a commit"):
        pack.pack("no-such-ref", tmp_path, NAME)


def test_a_pack_that_would_hold_no_package_json_is_refused(monorepo, tmp_path, monkeypatch):
    """Git run from inside the package resolves ls-tree's pathspecs against the subdir and lists nothing."""
    monorepo.package(NAME, ["src"], {"src/index.ts": b"export {};\n"})
    commit = monorepo.commit()
    monkeypatch.setattr(pack, "REPO", monorepo.root / "extensions" / NAME)
    with pytest.raises(ValueError, match="no package.json"):
        pack.pack(commit, tmp_path, NAME)


def test_the_worktree_packs_as_a_commit_of_it_would_hold_it(monorepo, tmp_path):
    monorepo.git("config", "core.autocrlf", "true")  # files on disk get CRLF; git stores LF
    monorepo.git("config", "core.filemode", "false")  # as on Windows: modes come from the index alone
    base = f"extensions/{NAME}"
    monorepo.package(
        NAME,
        ["bin", "src"],
        {
            "bin/tool": b'#!/bin/sh\nexec node "$0.js"\n',
            "src/index.ts": b"export const a = 1;\nexport const b = 2;\n",
            "src/edited.ts": b"// before\n",
        },
    )
    monorepo.git("add", "-A")
    monorepo.git("update-index", "--chmod=+x", f"{base}/bin/tool")
    monorepo.commit()
    for path in ("package.json", "bin/tool", "src/index.ts", "src/edited.ts"):
        (monorepo.root / base / path).unlink()
    monorepo.git("checkout", "--", ".")
    assert b"\r\n" in (monorepo.root / base / "src" / "index.ts").read_bytes()
    monorepo.write({f"{base}/src/edited.ts": b"// after\r\n", f"{base}/src/new.ts": b"export {};\r\n"})
    index = (monorepo.root / ".git" / "index").read_bytes()

    head = files(pack.pack("HEAD", tmp_path / "out", NAME).path)
    worktree = files(pack.pack(WORKTREE, tmp_path / "out", NAME).path)

    for name in ("pi-shellmode/package.json", "pi-shellmode/bin/tool", "pi-shellmode/src/index.ts"):
        assert worktree[name] == head[name]
    assert worktree["pi-shellmode/bin/tool"][0] == 0o755
    assert worktree["pi-shellmode/src/edited.ts"] == (0o644, b"// after\n")
    assert worktree["pi-shellmode/src/new.ts"] == (0o644, b"export {};\n")
    assert (monorepo.root / ".git" / "index").read_bytes() == index


def test_the_worktree_packs_a_same_size_edit_whose_mtime_matches_the_index(monorepo, tmp_path):
    monorepo.package(NAME, ["src"], {"src/edited.ts": b"// before\n"})
    monorepo.commit()
    edited = monorepo.root / "extensions" / NAME / "src" / "edited.ts"
    # An edit made in the second git wrote the index: same size, same mtime as the index records for the file.
    stamp = 1_000_000_000
    os.utime(edited, (stamp, stamp))
    monorepo.git("update-index", "--refresh")
    edited.write_bytes(b"// after!\n")
    os.utime(edited, (stamp, stamp))
    os.utime(monorepo.root / ".git" / "index", (stamp, stamp))

    assert files(pack.pack(WORKTREE, tmp_path / "out", NAME).path)["pi-shellmode/src/edited.ts"] == (
        0o644,
        b"// after!\n",
    )


def test_the_worktree_packs_without_ignored_build_output(monorepo, tmp_path):
    monorepo.write({".gitignore": b"dist/\n"})
    monorepo.package(NAME, ["src", "dist"], {"src/index.ts": b"export {};\n"})
    monorepo.commit()
    monorepo.write({f"extensions/{NAME}/dist/index.d.ts": b"export {};\n"})

    assert set(files(pack.pack(WORKTREE, tmp_path / "out", NAME).path)) == {
        "pi-shellmode/package.json",
        "pi-shellmode/src/index.ts",
    }


@pytest.mark.parametrize("ref", ["HEAD", WORKTREE])
def test_pack_carries_workspace_libraries_under_node_modules(ref, monorepo, tmp_path):
    """The container never runs npm install, so a workspace dependency ships inside the pack, transitively."""
    monorepo.write(
        {
            f"extensions/{NAME}/package.json": json.dumps(
                {"name": NAME, "files": ["src"], "dependencies": {"@s/pi-settings": "workspace:^", "left-pad": "^1"}}
            ).encode(),
            f"extensions/{NAME}/src/index.ts": b"import '@s/pi-settings';\n",
            "libs/pi-settings/package.json": json.dumps(
                {"name": "@s/pi-settings", "files": ["dist"], "dependencies": {"@s/pi-base": "workspace:*"}}
            ).encode(),
            "libs/pi-settings/src/index.ts": b"export {};\n",
            "libs/pi-settings/test/index.test.ts": b"test\n",
            "libs/pi-base/package.json": json.dumps({"name": "@s/pi-base", "files": ["dist"]}).encode(),
            "libs/pi-base/src/index.ts": b"export {};\n",
        }
    )
    monorepo.commit()
    assert sorted(files(pack.pack(ref, tmp_path, NAME).path)) == [
        f"{NAME}/node_modules/@s/pi-base/package.json",
        f"{NAME}/node_modules/@s/pi-base/src/index.ts",
        f"{NAME}/node_modules/@s/pi-settings/package.json",
        f"{NAME}/node_modules/@s/pi-settings/src/index.ts",
        f"{NAME}/package.json",
        f"{NAME}/src/index.ts",
    ]
