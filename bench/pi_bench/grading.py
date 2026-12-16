"""A SWE-rebench verifier that grades only the test run it makes itself.

Each task's test.sh runs the task's tests, then collects their reports from the build's report dirs: a `cat` or
`find` over every file there, or a `cp TEST-*.xml` to one path, which copies nothing once the glob matches two files.
The agent's own test runs write to the same dirs, so their stale reports get graded with the verifier's, or make
`cp` grade nothing. This verifier deletes those dirs, which only test runs write, before test.sh runs. The
agent's sources stay as they are.

Harbor imports this as `pi_bench.grading:FreshReports` (suite.toml's `verifier` for a source).
"""

from __future__ import annotations

import shlex
from typing import override

from harbor.models.trial.paths import EnvironmentPaths
from harbor.models.verifier.result import VerifierResult
from harbor.verifier.verifier import Verifier

# Maven Surefire and Failsafe, and Gradle: the report dirs SWE-rebench verifiers collect from.
REPORT_DIRS = ("*/target/surefire-reports", "*/target/failsafe-reports", "*/build/test-results")
CLEARED_LOG = "cleared-reports.txt"


def clear_command(root: str, log: str) -> str:
    """Delete every report dir on root's filesystem, listing each one, and any error, in log."""
    match = " -o ".join(f"-path {shlex.quote(pattern)}" for pattern in REPORT_DIRS)
    return (
        f"find {shlex.quote(root)} -xdev -type d \\( {match} \\) -prune -print -exec rm -rf -- {{}} +"
        f" > {shlex.quote(log)} 2>&1"
    )


class FreshReports(Verifier):
    @override
    async def verify(self) -> VerifierResult:
        log = EnvironmentPaths.for_os(self.environment.os).verifier_dir / CLEARED_LOG
        # A file an agent's leftover process removes mid-walk makes find exit 1; that is no reason to skip grading.
        await self.environment.exec(command=clear_command("/", log.as_posix()), user="root")
        return await super().verify()
