import pytest

from arms import agent_kwargs, describe, named


def test_one_unnamed_baseline_is_named_baseline():
    assert named("worktree", ["main"]) == {"baseline": "main", "candidate": "worktree"}


def test_named_baselines_keep_their_names_and_order_before_the_candidate():
    assert list(named("worktree", ["released=main", "default=pi:default"]).items()) == [
        ("released", "main"), ("default", "pi:default"), ("candidate", "worktree")]
    assert named("worktree", ["default=pi:default"]) == {"default": "pi:default", "candidate": "worktree"}


@pytest.mark.parametrize("candidate, baselines", [
    ("pi:nope", ["main"]),
    ("main", ["pi:nope"]),
    ("main", ["pi:codemode"]),
    ("main", ["main", "pi:default"]),
    ("main", ["a=main", "pi:default"]),
    ("main", ["a=main", "a=pi:default"]),
    ("main", ["candidate=pi:default"]),
    ("main", ["Default=pi:default"]),
    ("main", ["1x=main"]),
])
def test_an_arm_spec_that_cannot_be_named_or_run_is_refused(candidate, baselines):
    with pytest.raises(ValueError):
        named(candidate, baselines)


def test_a_palimpsest_arm_names_its_commit_or_before_the_first_one_its_tree():
    assert describe({"palimpsest": "main", "commit": "0123456789abcdef" * 2 + "01234567", "tree": "f" * 40}) == (
        "main (0123456789ab)")
    assert describe({"palimpsest": "worktree", "commit": None, "tree": "fedcba9876543210" * 2 + "01234567"}) == (
        "worktree (no commit, tree fedcba987654)")
    assert describe({"pi": "default", "settings": {}}) == "pi:default"


def test_a_palimpsest_arm_passes_its_ref_and_package_and_a_stock_arm_its_preset():
    assert agent_kwargs({"palimpsest": "main", "commit": None, "tree": "f", "package": "p.tar", "sha256": "0"}) == {
        "palimpsest": "main", "package": "p.tar"}
    assert agent_kwargs({"pi": "default", "settings": {}}) == {"pi": "default", "settings": {}}
