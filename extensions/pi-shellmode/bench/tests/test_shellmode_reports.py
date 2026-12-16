import json
import re
from pathlib import Path

import pytest

from pi_bench.report import report_md


def extension_arm(ref: str) -> dict:
    return {"extension": "pi-shellmode", "ref": ref, "commit": ref}


COMMITTED = {
    "ab-heldout-sonnet-5-5-shorter-section": {
        "kind": "ab",
        "model": "claude-sonnet-5-5",
        "judge_model": "claude-sonnet-5-5",
        "arms": {
            "baseline": extension_arm("ed91335c0d72594ff3abccec333a7dbc393a6a24"),
            "candidate": extension_arm("d2dd43d3f1d61b939e20a1d7a038bc9468654371"),
        },
    },
    "aa-heldout-sonnet-5-5-20261206": {
        "kind": "ab",
        "model": "claude-sonnet-5-5",
        "judge_model": "claude-sonnet-5-5",
        "arms": {
            "baseline": extension_arm("cb96996ee773b4de0bcb6b44e83315c1117361c7"),
            "candidate": extension_arm("cb96996ee773b4de0bcb6b44e83315c1117361c7"),
        },
    },
    "calibrate-sonnet-5-5-20261206-long": {
        "kind": "calibrate",
        "model": "claude-sonnet-5-5",
        "judge_model": "claude-sonnet-5-5",
        "arms": {"baseline": {"extension": "pi-shellmode", "ref": "main", "commit": "cb96996ee773"}},
    },
}


def without_source_tables(text: str) -> str:
    return re.sub(r"\n\*\*(By source|Secondary)\b.*?(?=\n## |\n\*\*Excluded|\Z)", "", text, flags=re.S)


@pytest.mark.parametrize("name", COMMITTED)
def test_a_one_baseline_report_reads_as_the_committed_one_besides_the_source_tables(name):
    results = Path(__file__).parent / "fixtures" / "reports" / name
    recs = [json.loads(line) for line in (results / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    plan = {"name": name, **COMMITTED[name]}
    assert without_source_tables(report_md(plan, recs)) == (results / "report.md").read_text(encoding="utf-8")
