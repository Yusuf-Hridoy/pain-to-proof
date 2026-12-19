import json
from pathlib import Path

from tools.lab_common.validate_all_summaries import validate_all


def write_case(cases_dir: Path, folder: str, summary: dict | None) -> Path:
    case_dir = cases_dir / folder
    case_dir.mkdir(parents=True, exist_ok=True)
    if summary is not None:
        results = case_dir / "results"
        results.mkdir(parents=True, exist_ok=True)
        (results / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    return case_dir


def good_summary(case_id: str) -> dict:
    return {
        "case_id": case_id,
        "version": "v0",
        "status": "coming-next",
        "headline": {"value": None, "label": "Results coming soon"},
        "run": {},
    }


def test_validate_all_reports_missing_summary_file(tmp_path):
    write_case(tmp_path, "02-y", None)
    errors = validate_all(tmp_path)
    assert len(errors) == 1
    assert "02-y" in errors[0] and "summary.json" in errors[0]


def test_validate_all_reports_case_id_mismatch(tmp_path):
    write_case(tmp_path, "01-a", good_summary("01-b"))
    errors = validate_all(tmp_path)
    assert len(errors) == 1
    assert "01-a" in errors[0] and "01-b" in errors[0]


def test_validate_all_ok_returns_empty_list(tmp_path):
    write_case(tmp_path, "01-a", good_summary("01-a"))
    write_case(tmp_path, "02-b", good_summary("02-b"))
    assert validate_all(tmp_path) == []


def test_validate_all_reports_a_folder_with_a_wrong_name(tmp_path):
    (tmp_path / "04-Bad-Name").mkdir()
    errors = validate_all(tmp_path)
    assert len(errors) == 1
    assert "04-Bad-Name" in errors[0]
