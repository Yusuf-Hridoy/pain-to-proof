import sys
from pathlib import Path

import pytest

from tools.swap_check.check_two_trees import check_two_trees

ZOO = Path(__file__).parent / "bug_zoo"


@pytest.mark.parametrize(
    "case,expected",
    [
        ("proven", "PROVEN"),
        ("not_proven", "NOT PROVEN"),
        ("only_crashes", "ONLY CRASHES"),
        ("tampered", "TAMPERED"),
        ("regression", "REGRESSION"),
        ("corrected_test", "PROVEN"),
        ("already_failing_old_test", "PROVEN"),
        ("no_tests", "NO TESTS"),
        ("hangs", "COULD NOT RUN"),
    ],
)
def test_bug_zoo_gets_the_right_verdict(case, expected):
    decision, _ = check_two_trees(
        ZOO / case / "base",
        ZOO / case / "head",
        sys.executable,
        sys.executable,
        timeout_s=5 if case == "hangs" else 60,
    )
    assert decision.verdict == expected


def test_the_hanging_case_says_it_timed_out():
    decision, _ = check_two_trees(
        ZOO / "hangs" / "base",
        ZOO / "hangs" / "head",
        sys.executable,
        sys.executable,
        timeout_s=5,
    )
    assert "too long" in decision.reason
