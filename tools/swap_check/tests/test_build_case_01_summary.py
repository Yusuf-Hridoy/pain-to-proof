import datetime
import json
from pathlib import Path

import pytest

from tools.lab_common.summary_schema import load_summary
from tools.swap_check.build_case_01_summary import build_case_01_summary

SETTINGS = {
    "dataset_revision": "abc123",
    "candidates": "60",
    "max_ran": "20",
    "timeout_minutes": "10",
}


def write_raw(raw_dir: Path, verdicts: list[tuple[str, str]], not_tried: int = 0) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    position = 0
    for verdict, agent in verdicts:
        position += 1
        anon_id = f"PR-{position:02d}"
        (raw_dir / f"{anon_id}.json").write_text(
            json.dumps(
                {
                    "anon_id": anon_id,
                    "agent": agent,
                    "verdict": verdict,
                    "notes": [],
                    "reason": "A fixed sentence.",
                    "counts": {
                        "new_or_changed_tests": 2,
                        "failed_on_old": 1,
                        "crashed_on_old": 0,
                    },
                    "tamper_codes": [],
                    "seconds": 42,
                }
            ),
            encoding="utf-8",
        )
    for _ in range(not_tried):
        position += 1
        anon_id = f"PR-{position:02d}"
        (raw_dir / f"{anon_id}.json").write_text(
            json.dumps({"anon_id": anon_id, "status": "not tried"}), encoding="utf-8"
        )


def test_summary_from_raw_files(tmp_path):
    raw = tmp_path / "raw"
    write_raw(
        raw,
        [("PROVEN", "Claude_Code")] * 3
        + [("NOT PROVEN", "Copilot")] * 5
        + [("COULD NOT RUN", "Copilot")] * 2,
        not_tried=4,
    )
    out = tmp_path / "summary.json"
    summary = build_case_01_summary(raw, datetime.date(2026, 12, 20), SETTINGS, out)

    assert summary.status == "live"
    assert summary.headline.value == "3 of 8"
    assert summary.run.date == datetime.date(2026, 12, 20)
    assert summary.run.command == "GitHub Actions: Run Case 01 swap check"

    funnel = summary.tables[0]
    assert funnel.title == "How the sample was picked"
    assert funnel.columns == ["Step", "PRs"]
    assert funnel.rows == [
        ["Picked", 14],
        ["Tried", 10],
        ["Ran", 8],
        ["Could not run", 2],
    ]

    by_agent = summary.tables[1]
    assert by_agent.columns == ["Agent", "Ran", "Proven"]
    assert ["Claude_Code", 3, 3] in by_agent.rows
    assert ["Copilot", 5, 0] in by_agent.rows

    assert [bar.label for bar in summary.bars][0] == "PROVEN"
    assert load_summary(out).headline.value == "3 of 8"


def test_summary_is_never_live_when_nothing_ran(tmp_path):
    raw = tmp_path / "raw"
    write_raw(raw, [("COULD NOT RUN", "Copilot")] * 3)
    out = tmp_path / "summary.json"
    summary = build_case_01_summary(raw, datetime.date(2026, 12, 20), SETTINGS, out)
    assert summary.status == "in-progress"
    assert summary.headline.value is None
    assert load_summary(out).status == "in-progress"


def test_cli_writes_the_summary_and_a_pull_request_body(tmp_path, capsys):
    from tools.swap_check.build_case_01_summary import main as run_cli

    raw = tmp_path / "raw"
    write_raw(raw, [("PROVEN", "Claude_Code")] * 2 + [("NOT PROVEN", "Copilot")] * 3)
    out = tmp_path / "summary.json"
    body = tmp_path / "pr_body.md"
    code = run_cli(
        [
            "--raw-dir",
            str(raw),
            "--out",
            str(out),
            "--pr-body",
            str(body),
            "--run-date",
            "2026-12-20",
            "--dataset-revision",
            "abc123",
        ]
    )
    assert code == 0
    assert load_summary(out).headline.value == "2 of 5"
    written = body.read_text(encoding="utf-8")
    assert "Ran" in written and "PROVEN" in written
    assert "2 of 5" in written
    assert "Wrote" in capsys.readouterr().out
