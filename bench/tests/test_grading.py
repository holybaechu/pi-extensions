import subprocess
from pathlib import Path

from harbor.models.job.config import JobConfig
from harbor.utils.import_path import import_class
from harbor.verifier.base import BaseVerifier

from pi_bench import extension
from pi_bench import grading
from pi_bench import supervisor


def tree(root: Path, files: list[str]) -> None:
    for name in files:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("x")


# What an agent's own test runs leave: reports of classes the verifier does not run.
STALE_DIRS = [
    "repo/server/test/target/surefire-reports",
    "repo/server/test/target/failsafe-reports",
    "repo/webserver/build/test-results",
]
STALE = [
    f"{STALE_DIRS[0]}/TEST-org.example.OtherTest.xml",
    f"{STALE_DIRS[1]}/TEST-org.example.OtherIT.xml",
    f"{STALE_DIRS[2]}/test/TEST-org.example.OtherTest.xml",
]
KEPT = [
    "repo/server/test/src/main/java/org/example/OtherTest.java",
    "repo/server/test/target/classes/org/example/OtherTest.class",
    "repo/webserver/build/classes/java/main/Server.class",
    "repo/docs/test-results/notes.md",
]


def test_clearing_deletes_the_agents_test_reports_and_keeps_its_sources_and_builds(tmp_path):
    tree(tmp_path, STALE + KEPT)
    log = tmp_path / "cleared.txt"
    subprocess.run(["sh", "-c", grading.clear_command(tmp_path.as_posix(), log.as_posix())], check=True)
    assert [name for name in STALE + KEPT if (tmp_path / name).exists()] == KEPT
    assert sorted(log.read_text().split()) == sorted((tmp_path / name).as_posix() for name in STALE_DIRS)


def config_for(source: str, name: str, tmp_path: Path) -> JobConfig:
    plan = {
        "model": "claude-sonnet-5-5",
        "package": "pi-shellmode",
        "arms": {"baseline": {"extension": "pi-shellmode", "ref": "main", "package": "x.tar"}},
        "token_file": "unused",
    }
    run = {
        "key": {"task": f"{source}:{name}", "arm": "baseline", "rep": 1, "model": "m"},
        "source": source,
        "name": name,
    }
    config = extension.load("pi-shellmode").suite
    return JobConfig.model_validate(supervisor.job_config(plan, run, tmp_path, config)[0])


def test_a_swe_rebench_run_is_graded_by_the_verifier_that_clears_stale_reports(tmp_path):
    verifier = config_for("swe-rebench", "apache__hugegraph-3037", tmp_path).verifier
    assert import_class(verifier.import_path, base=BaseVerifier, label="verifier") is grading.FreshReports


def test_other_sources_keep_harbors_verifier(tmp_path):
    assert config_for("terminal-bench", "cad-model", tmp_path).verifier.import_path is None
