"""The first real run is kept as the before picture for the case page.

These numbers are quoted on the case page, so a test guards them. The files
are copies of the run's own output and are never edited.
"""

import json
from pathlib import Path

FIRST_RUN = Path("cases/01-green-checks-prove-nothing/results/first_run")

# Nothing in a kept file may name a real project.
FORBIDDEN_KEYS = ("repo", "pr_number", "path")


def raw_records() -> list[dict]:
    return [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((FIRST_RUN / "raw").glob("*.json"))
    ]


def test_first_run_has_26_tried_and_20_ran():
    records = raw_records()
    assert len(records) == 60

    tried = [record for record in records if "verdict" in record]
    assert len(tried) == 26

    ran = [record for record in tried if record["verdict"] != "COULD NOT RUN"]
    assert len(ran) == 20

    summary = json.loads((FIRST_RUN / "summary.json").read_text(encoding="utf-8"))
    assert summary["headline"]["value"] == "0 of 20"

    for record in records:
        for key in FORBIDDEN_KEYS:
            assert key not in record
