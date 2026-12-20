import pytest

from tools.aidev_selection.select_aidev_prs import Candidate
from tools.swap_check.guard_against_identifiers import find_identifiers

CANDIDATE = Candidate(
    anon_id="PR-07",
    repo_full_name="someowner/somerepo",
    pr_number=412,
    agent="Claude_Code",
    created_at="2026-02-01T10:00:00Z",
)


def test_repo_name_in_text_is_found():
    found = find_identifiers("the fix landed in somerepo today", CANDIDATE, [])
    assert found


def test_owner_in_text_is_found():
    assert find_identifiers("opened by someowner", CANDIDATE, [])


def test_pr_number_as_whole_word_is_found_but_not_inside_other_numbers():
    assert find_identifiers("see #412 for details", CANDIDATE, [])
    assert find_identifiers("the number is 412", CANDIDATE, [])
    assert find_identifiers("the number is 1412999", CANDIDATE, []) == []


def test_file_path_from_extra_is_found():
    found = find_identifiers(
        "it broke in src/cart.py", CANDIDATE, ["src/cart.py", "test_cart"]
    )
    assert found


def test_clean_text_has_no_identifiers():
    text = '{"anon_id": "PR-07", "verdict": "NOT PROVEN", "seconds": 12}'
    assert find_identifiers(text, CANDIDATE, ["src/cart.py"]) == []
