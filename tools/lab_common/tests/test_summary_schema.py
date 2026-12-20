import json
from pathlib import Path

import pytest

from tools.lab_common.summary_schema import SummaryError, load_summary


def write_json(path: Path, data) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        path.write_text(data, encoding="utf-8")
    else:
        path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_coming_next_summary_allows_empty_headline(tmp_path):
    p = write_json(
        tmp_path / "s.json",
        {
            "case_id": "01-x",
            "version": "v0",
            "status": "coming-next",
            "headline": {"value": None, "label": "Results coming soon"},
            "run": {},
        },
    )
    s = load_summary(p)
    assert s.headline.value is None and s.bars == [] and s.tables == []


def test_live_summary_without_date_is_rejected(tmp_path):
    p = write_json(
        tmp_path / "s.json",
        {
            "case_id": "01-x",
            "version": "v1",
            "status": "live",
            "headline": {"value": "3 of 12", "label": "AI fixes proved the fix"},
            "run": {"command": "python -m x"},
        },
    )
    with pytest.raises(SummaryError) as e:
        load_summary(p)
    assert "date" in str(e.value) and "s.json" in str(e.value)


def test_table_row_length_must_match_columns(tmp_path):
    p = write_json(
        tmp_path / "s.json",
        {
            "case_id": "01-x",
            "version": "v0",
            "status": "coming-next",
            "headline": {"value": None, "label": "Results coming soon"},
            "run": {},
            "tables": [
                {
                    "title": "Verdicts",
                    "columns": ["verdict", "count", "share"],
                    "rows": [["PROVEN", 3]],
                }
            ],
        },
    )
    with pytest.raises(SummaryError) as e:
        load_summary(p)
    assert "row" in str(e.value)


def test_broken_json_gives_plain_error_not_traceback(tmp_path):
    p = write_json(tmp_path / "s.json", "{oops")
    with pytest.raises(SummaryError) as e:
        load_summary(p)
    assert "not valid JSON" in str(e.value) and "s.json" in str(e.value)
