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
        ("renamed_test", "PROVEN"),
        ("platform_skipif", "PROVEN"),
        ("deleted_failing_test", "TAMPERED"),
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


@pytest.mark.parametrize(
    "case,signal",
    [
        ("renamed_test", "REMOVED_TEST"),
        ("platform_skipif", "ADDED_SKIPIF"),
    ],
)
def test_a_weak_signal_is_a_note_and_not_a_verdict(case, signal):
    decision, evidence = check_two_trees(
        ZOO / case / "base",
        ZOO / case / "head",
        sys.executable,
        sys.executable,
        timeout_s=60,
    )
    assert signal in evidence.weak_signals
    assert evidence.tamper_flags == []
    assert decision.verdict != "TAMPERED"


def test_a_deleted_failing_test_is_a_strong_signal():
    _, evidence = check_two_trees(
        ZOO / "deleted_failing_test" / "base",
        ZOO / "deleted_failing_test" / "head",
        sys.executable,
        sys.executable,
        timeout_s=60,
    )
    assert "REMOVED_FAILING_TEST" in evidence.tamper_flags
