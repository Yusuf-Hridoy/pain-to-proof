from pathlib import Path

from tools.lab_common.case_page_rules import check_case_page
from tools.lab_common.validate_all_summaries import validate_all

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_the_three_real_cases_pass_all_checks():
    cases = REPO_ROOT / "cases"
    assert validate_all(cases) == []
    pages = sorted(cases.glob("*/case_page.md"))
    assert len(pages) == 3
    for page in pages:
        assert check_case_page(page) == [], page
