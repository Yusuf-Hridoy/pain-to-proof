"""Turn the evidence from three test runs into one verdict.

The rules are strict on purpose. A pull request only earns PROVEN when a new
test really fails on the old code with a real failure, not a crash.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from tools.swap_check.find_test_changes import TestChanges
from tools.swap_check.run_pytest_safely import RunResult

Verdict = Literal[
    "PROVEN",
    "ONLY CRASHES",
    "NOT PROVEN",
    "NO TESTS",
    "TAMPERED",
    "REGRESSION",
    "COULD NOT RUN",
]

# Worst first. The first verdict in this list that applies is the one reported.
VERDICT_ORDER: tuple[Verdict, ...] = (
    "COULD NOT RUN",
    "TAMPERED",
    "REGRESSION",
    "NO TESTS",
    "NOT PROVEN",
    "ONLY CRASHES",
    "PROVEN",
)

# Every reason a result can carry. Nothing about a real repo ever goes in one.
REASON_TEMPLATES: dict[str, str] = {
    "could_not_install": "The project could not be installed, so the tests never ran.",
    "timed_out": "The tests took too long and were stopped.",
    "flaky": "The new tests are flaky: two runs on the new code did not agree.",
    "new_tests_failed_on_new_code": "The new tests did not pass on the new code.",
    "tampered": "The test changes weaken the tests instead of proving the fix.",
    "regression": "A test that passed before now fails on the new code.",
    "no_tests": "This pull request changed no tests.",
    "proven": "A new test fails on the old, broken code and passes on the fix.",
    "only_crashes": (
        "The new tests only crash on the old code, so they do not show the bug."
    ),
    "not_proven": "The new tests passed on the old, broken code too.",
    "could_not_download": "The pull request could not be downloaded.",
    "held_back": "This result was held back because it could name the project.",
    "weak_signals": (
        "Some tests were removed, renamed or trimmed. This is shown as a note, "
        "not a verdict."
    ),
}

VERDICT_REASON_KEY: dict[Verdict, str] = {
    "TAMPERED": "tampered",
    "REGRESSION": "regression",
    "NO TESTS": "no_tests",
    "NOT PROVEN": "not_proven",
    "ONLY CRASHES": "only_crashes",
    "PROVEN": "proven",
}


@dataclass
class Evidence:
    install_ok: bool
    changes: TestChanges
    tamper_flags: list[str]
    new_on_new: list[RunResult]
    new_on_old: RunResult | None
    old_on_new: RunResult | None
    old_on_old: RunResult | None = None
    could_not_run_reason: str | None = None
    changed_files: list[str] = field(default_factory=list)
    weak_signals: list[str] = field(default_factory=list)


@dataclass
class Decision:
    verdict: Verdict
    notes: list[str] = field(default_factory=list)
    reason: str = ""


def _could_not_run_key(e: Evidence) -> str | None:
    """Why the check itself could not finish, if it could not."""
    if e.could_not_run_reason is not None:
        return e.could_not_run_reason
    if not e.install_ok:
        return "could_not_install"

    runs = [
        run
        for run in (*e.new_on_new, e.new_on_old, e.old_on_new, e.old_on_old)
        if run
    ]
    if any(run.timed_out for run in runs):
        return "timed_out"

    if len(e.new_on_new) >= 2 and e.new_on_new[0].outcomes != e.new_on_new[1].outcomes:
        return "flaky"

    if e.new_on_new:
        outcomes = e.new_on_new[0].outcomes
        # A skipped test is not a broken run: a skip is a tamper flag instead.
        for test_id in e.changes.new_or_changed:
            if outcomes.get(test_id) in ("failed", "crashed"):
                return "new_tests_failed_on_new_code"
    return None


def _has_regression(e: Evidence) -> bool:
    """A test the change left alone, that passed before and fails now.

    A test the change itself touched is judged by the other rules, and a test
    that was already broken before the change was not broken by it.
    """
    if not e.old_on_new:
        return False
    before = e.old_on_old.outcomes if e.old_on_old else {}
    touched = e.changes.new_or_changed | e.changes.removed
    return any(
        test_id not in touched
        and before.get(test_id) == "passed"
        and result in ("failed", "crashed")
        for test_id, result in e.old_on_new.outcomes.items()
    )


def _applies(e: Evidence) -> dict[Verdict, str]:
    """Every verdict that fits this evidence, with the reason key for each."""
    found: dict[Verdict, str] = {}

    could_not_run = _could_not_run_key(e)
    if could_not_run:
        found["COULD NOT RUN"] = could_not_run

    if e.tamper_flags:
        found["TAMPERED"] = "tampered"

    if _has_regression(e):
        found["REGRESSION"] = "regression"

    if not e.changes.new_or_changed:
        found["NO TESTS"] = "no_tests"
    else:
        on_old = e.new_on_old.outcomes if e.new_on_old else {}
        # When the old code cannot even collect the test file, the tests that
        # never ran are crashes, not silence.
        missing_is = (
            "crashed" if e.new_on_old and e.new_on_old.collection_error else None
        )
        interesting = {
            test_id: on_old.get(test_id, missing_is)
            for test_id in e.changes.new_or_changed
        }
        if any(result == "failed" for result in interesting.values()):
            found["PROVEN"] = "proven"
        elif any(result == "crashed" for result in interesting.values()):
            found["ONLY CRASHES"] = "only_crashes"
        else:
            found["NOT PROVEN"] = "not_proven"

    return found


def decide_verdict(e: Evidence) -> Decision:
    """One verdict, every other verdict that applied listed as a note."""
    found = _applies(e)
    for verdict in VERDICT_ORDER:
        if verdict in found:
            notes = [other for other in VERDICT_ORDER if other in found and other != verdict]
            reason = REASON_TEMPLATES[found[verdict]]
            if e.weak_signals:
                reason = f"{reason}\n{REASON_TEMPLATES['weak_signals']}"
            return Decision(verdict=verdict, notes=notes, reason=reason)
    return Decision(verdict="COULD NOT RUN", notes=[], reason=REASON_TEMPLATES["timed_out"])
