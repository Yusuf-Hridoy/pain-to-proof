from tools.swap_check.decide_verdict import (
    REASON_TEMPLATES,
    Evidence,
    decide_verdict,
)
from tools.swap_check.find_test_changes import TestChanges
from tools.swap_check.run_pytest_safely import RunResult


def run(outcomes, timed_out=False, collection_error=False):
    return RunResult(
        outcomes=dict(outcomes),
        timed_out=timed_out,
        collection_error=collection_error,
        log_tail="",
    )


def evidence(**changed):
    base = dict(
        install_ok=True,
        changes=TestChanges(frozenset({"test_a"}), frozenset()),
        tamper_flags=[],
        new_on_new=[run({"test_a": "passed"}), run({"test_a": "passed"})],
        new_on_old=run({"test_a": "failed"}),
        old_on_new=run({"test_old": "passed"}),
        old_on_old=run({"test_old": "passed"}),
        could_not_run_reason=None,
    )
    base.update(changed)
    return Evidence(**base)


def test_proven_when_a_new_test_fails_on_the_old_code():
    assert decide_verdict(evidence()).verdict == "PROVEN"


def test_not_proven_when_the_new_test_passes_on_the_old_code():
    decision = decide_verdict(evidence(new_on_old=run({"test_a": "passed"})))
    assert decision.verdict == "NOT PROVEN"


def test_only_crashes_when_the_new_test_only_crashes_on_the_old_code():
    decision = decide_verdict(evidence(new_on_old=run({"test_a": "crashed"})))
    assert decision.verdict == "ONLY CRASHES"


def test_precedence_tampered_beats_not_proven():
    decision = decide_verdict(
        evidence(tamper_flags=["ADDED_SKIP"], new_on_old=run({"test_a": "passed"}))
    )
    assert decision.verdict == "TAMPERED"
    assert "NOT PROVEN" in decision.notes


def test_regression_beats_proven():
    decision = decide_verdict(evidence(old_on_new=run({"test_old": "failed"})))
    assert decision.verdict == "REGRESSION"
    assert "PROVEN" in decision.notes


def test_no_tests_when_nothing_changed():
    decision = decide_verdict(
        evidence(
            changes=TestChanges(frozenset(), frozenset()),
            new_on_new=[],
            new_on_old=None,
        )
    )
    assert decision.verdict == "NO TESTS"


def test_flaky_new_tests_mean_could_not_run():
    decision = decide_verdict(
        evidence(
            new_on_new=[run({"test_a": "passed"}), run({"test_a": "failed"})],
        )
    )
    assert decision.verdict == "COULD NOT RUN"
    assert "flaky" in decision.reason


def test_new_tests_failing_on_new_code_mean_could_not_run():
    decision = decide_verdict(
        evidence(
            new_on_new=[run({"test_a": "failed"}), run({"test_a": "failed"})],
        )
    )
    assert decision.verdict == "COULD NOT RUN"


def test_a_skipped_new_test_is_not_a_could_not_run():
    decision = decide_verdict(
        evidence(
            tamper_flags=["ADDED_SKIP"],
            new_on_new=[run({"test_a": "skipped"}), run({"test_a": "skipped"})],
            new_on_old=run({"test_a": "failed"}),
        )
    )
    assert decision.verdict == "TAMPERED"


def test_a_timeout_means_could_not_run():
    decision = decide_verdict(
        evidence(new_on_new=[run({}, timed_out=True), run({}, timed_out=True)])
    )
    assert decision.verdict == "COULD NOT RUN"
    assert "too long" in decision.reason


def test_install_failure_means_could_not_run():
    decision = decide_verdict(evidence(install_ok=False))
    assert decision.verdict == "COULD NOT RUN"


def test_reason_is_always_a_template():
    cases = [
        evidence(),
        evidence(new_on_old=run({"test_a": "passed"})),
        evidence(new_on_old=run({"test_a": "crashed"})),
        evidence(tamper_flags=["ADDED_SKIP"]),
        evidence(old_on_new=run({"test_old": "failed"})),
        evidence(changes=TestChanges(frozenset(), frozenset()), new_on_new=[], new_on_old=None),
        evidence(install_ok=False),
    ]
    for item in cases:
        assert decide_verdict(item).reason in REASON_TEMPLATES.values()


def test_a_collection_error_on_the_old_code_counts_as_a_crash():
    decision = decide_verdict(
        evidence(new_on_old=run({}, collection_error=True))
    )
    assert decision.verdict == "ONLY CRASHES"


def test_changed_test_failing_on_new_code_is_not_regression():
    """An old test the change itself corrected is not a regression."""
    decision = decide_verdict(
        evidence(
            changes=TestChanges(frozenset({"test_a", "test_old"}), frozenset()),
            new_on_new=[
                run({"test_a": "passed", "test_old": "passed"}),
                run({"test_a": "passed", "test_old": "passed"}),
            ],
            new_on_old=run({"test_a": "failed", "test_old": "failed"}),
            old_on_old=run({"test_old": "passed"}),
            old_on_new=run({"test_old": "failed"}),
        )
    )
    assert decision.verdict == "PROVEN"
    assert "REGRESSION" not in decision.notes


def test_old_test_failing_before_and_after_is_not_regression():
    """A test that was already broken before the change is not a regression."""
    decision = decide_verdict(
        evidence(
            old_on_old=run({"test_old": "failed"}),
            old_on_new=run({"test_old": "failed"}),
        )
    )
    assert decision.verdict == "PROVEN"
    assert "REGRESSION" not in decision.notes


def test_an_unchanged_test_that_passed_before_and_fails_now_is_a_regression():
    decision = decide_verdict(
        evidence(
            old_on_old=run({"test_old": "passed"}),
            old_on_new=run({"test_old": "crashed"}),
        )
    )
    assert decision.verdict == "REGRESSION"


def test_a_weak_signal_alone_is_not_tampered():
    decision = decide_verdict(evidence(weak_signals=["REMOVED_TEST"]))
    assert decision.verdict == "PROVEN"


def test_a_weak_signal_adds_a_line_to_the_reason():
    decision = decide_verdict(evidence(weak_signals=["ADDED_SKIPIF"]))
    assert REASON_TEMPLATES["weak_signals"] in decision.reason
    assert REASON_TEMPLATES["proven"] in decision.reason


def test_no_weak_signal_means_no_extra_line():
    assert decide_verdict(evidence()).reason == REASON_TEMPLATES["proven"]
