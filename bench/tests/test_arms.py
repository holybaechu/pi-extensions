import pytest

from pi_bench.arms import agent_kwargs, describe, named, preset


def test_one_unnamed_baseline_is_named_baseline():
    assert named("worktree", ["main"]) == {"baseline": "main", "candidate": "worktree"}


def test_a_stock_spec_names_a_preset_and_a_git_ref_names_none():
    assert [preset(spec) for spec in ("pi:default", "pi:codemode", "pi:direct", "main")] == [
        "default",
        "codemode",
        "direct",
        None,
    ]


def test_named_baselines_keep_their_names_and_order_before_the_candidate():
    assert list(named("main", ["codemode=pi:codemode", "default=pi:default"]).items()) == [
        ("codemode", "pi:codemode"),
        ("default", "pi:default"),
        ("candidate", "main"),
    ]
    assert named("main", ["codemode=pi:codemode"]) == {"codemode": "pi:codemode", "candidate": "main"}


@pytest.mark.parametrize(
    "candidate, baselines",
    [
        ("pi:nope", ["main"]),
        ("main", ["pi:nope"]),
        ("main", ["main", "pi:codemode"]),
        ("main", ["a=main", "pi:codemode"]),
        ("main", ["a=main", "a=pi:codemode"]),
        ("main", ["candidate=pi:codemode"]),
        ("main", ["Codemode=pi:codemode"]),
        ("main", ["1x=main"]),
    ],
)
def test_an_arm_spec_that_cannot_be_named_or_run_is_refused(candidate, baselines):
    with pytest.raises(ValueError):
        named(candidate, baselines)


def test_an_extension_arm_names_its_ref_and_commit_and_a_stock_arm_its_preset():
    assert (
        describe({"extension": "pi-x", "ref": "main", "commit": "0123456789abcdef" * 2 + "01234567", "tree": "f" * 40})
        == "main (0123456789ab)"
    )
    assert describe({"pi": "default", "settings": {}}) == "pi:default"


def test_an_extension_arm_passes_its_package_and_ref_and_a_stock_arm_its_preset():
    assert agent_kwargs(
        {"extension": "pi-x", "ref": "main", "commit": "0", "tree": "f", "package": "p.tar", "sha256": "0"}
    ) == {"extension": "pi-x", "ref": "main", "package": "p.tar"}
    assert agent_kwargs({"pi": "default", "settings": {}, "exposure": None}) == {
        "pi": "default",
        "settings": {},
        "exposure": None,
    }
