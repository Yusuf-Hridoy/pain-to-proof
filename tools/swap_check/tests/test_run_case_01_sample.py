import json
from pathlib import Path

from tools.aidev_selection.select_aidev_prs import Candidate
from tools.swap_check import run_case_01_sample as sample
from tools.swap_check.decide_verdict import REASON_TEMPLATES, Decision, Evidence
from tools.swap_check.find_test_changes import TestChanges

MAP = [
    {
        "anon_id": "PR-01",
        "repo_full_name": "someowner/somerepo",
        "pr_number": 412,
        "agent": "Claude_Code",
        "created_at": "2026-02-01T10:00:00Z",
    },
    {
        "anon_id": "PR-02",
        "repo_full_name": "otherowner/otherrepo",
        "pr_number": 77,
        "agent": "Devin",
        "created_at": "2026-02-02T10:00:00Z",
    },
]


def write_map(tmp_path: Path) -> Path:
    path = tmp_path / "private_pr_map.json"
    path.write_text(json.dumps(MAP), encoding="utf-8")
    return path


def empty_evidence(changed_files: list[str] | None = None) -> Evidence:
    return Evidence(
        install_ok=True,
        changes=TestChanges(frozenset({"test_a"}), frozenset()),
        tamper_flags=[],
        new_on_new=[],
        new_on_old=None,
        old_on_new=None,
        changed_files=list(changed_files or []),
    )


def fake_plumbing(monkeypatch, decision: Decision):
    monkeypatch.setattr(sample, "fetch_pr_shas", lambda *a, **k: ("base1", "head1"))
    monkeypatch.setattr(sample, "clone_commits", lambda *a, **k: Path("."))
    monkeypatch.setattr(
        sample, "check_git_pr", lambda *a, **k: (decision, empty_evidence())
    )


def test_sample_writes_one_anonymous_result(tmp_path, monkeypatch):
    fake_plumbing(
        monkeypatch,
        Decision(verdict="NOT PROVEN", notes=[], reason="A fixed sentence."),
    )
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)
    written = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert written["anon_id"] == "PR-01"
    assert written["verdict"] == "NOT PROVEN"
    assert "somerepo" not in json.dumps(written)


def test_a_leaky_result_is_held_back_and_the_run_continues(tmp_path, monkeypatch):
    monkeypatch.setattr(sample, "fetch_pr_shas", lambda *a, **k: ("base1", "head1"))
    monkeypatch.setattr(sample, "clone_commits", lambda *a, **k: Path("."))
    seen: list[int] = []

    def answer(*args, **kwargs):
        seen.append(1)
        if len(seen) == 1:
            reason = "The tests in somerepo passed on the old code too."
        else:
            reason = "A fixed sentence."
        return Decision(verdict="NOT PROVEN", notes=[], reason=reason), empty_evidence()

    monkeypatch.setattr(sample, "check_git_pr", answer)
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)

    held = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert held["verdict"] == "COULD NOT RUN"
    assert held["reason"] == REASON_TEMPLATES["held_back"]
    assert "somerepo" not in json.dumps(held)

    second = json.loads((out / "raw" / "PR-02.json").read_text(encoding="utf-8"))
    assert second["verdict"] == "NOT PROVEN"


def test_a_changed_file_path_in_the_record_is_held_back(tmp_path, monkeypatch):
    monkeypatch.setattr(sample, "fetch_pr_shas", lambda *a, **k: ("base1", "head1"))
    monkeypatch.setattr(sample, "clone_commits", lambda *a, **k: Path("."))
    monkeypatch.setattr(
        sample,
        "check_git_pr",
        lambda *a, **k: (
            Decision(
                verdict="NOT PROVEN",
                notes=["the change was in src/cart.py"],
                reason="A fixed sentence.",
            ),
            empty_evidence(["src/cart.py"]),
        ),
    )
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)
    held = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert held["verdict"] == "COULD NOT RUN"
    assert held["reason"] == REASON_TEMPLATES["held_back"]


def test_a_count_equal_to_the_pr_number_is_not_held_back(tmp_path, monkeypatch):
    fake_plumbing(
        monkeypatch,
        Decision(verdict="NOT PROVEN", notes=[], reason="A fixed sentence."),
    )
    monkeypatch.setattr(sample.time, "monotonic", _clock_that_takes(412))
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)
    written = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert written["verdict"] == "NOT PROVEN"
    assert written["seconds"] == 412


def _clock_that_takes(seconds: int):
    ticks = iter(range(0, 100000, seconds))

    def clock() -> float:
        return float(next(ticks))

    return clock


def test_one_bad_pr_becomes_could_not_run(tmp_path, monkeypatch):
    monkeypatch.setattr(sample, "fetch_pr_shas", lambda *a, **k: ("base1", "head1"))
    monkeypatch.setattr(sample, "clone_commits", lambda *a, **k: Path("."))

    def boom(*args, **kwargs):
        raise RuntimeError("the network went away")

    monkeypatch.setattr(sample, "check_git_pr", boom)
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)
    written = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert written["verdict"] == "COULD NOT RUN"


def test_clean_environment_hides_the_token():
    env = sample.clean_environment(
        {
            "GITHUB_TOKEN": "secret",
            "GITHUB_REPOSITORY": "owner/repo",
            "ACTIONS_RUNTIME_TOKEN": "secret",
            "RUNNER_TEMP": "/tmp",
            "PATH": "/usr/bin",
        }
    )
    assert "GITHUB_TOKEN" not in env
    assert "GITHUB_REPOSITORY" not in env
    assert "ACTIONS_RUNTIME_TOKEN" not in env
    assert "RUNNER_TEMP" not in env
    assert env["PATH"] == "/usr/bin"


def test_a_failed_download_says_so(tmp_path, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("the network went away")

    monkeypatch.setattr(sample, "fetch_pr_shas", boom)
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)
    written = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert written["verdict"] == "COULD NOT RUN"
    assert written["reason"] == REASON_TEMPLATES["could_not_download"]


def test_a_failed_clone_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(sample, "fetch_pr_shas", lambda *a, **k: ("base1", "head1"))

    def boom(*args, **kwargs):
        raise RuntimeError("a git step failed")

    monkeypatch.setattr(sample, "clone_commits", boom)
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)
    written = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert written["reason"] == REASON_TEMPLATES["could_not_download"]


def test_a_failed_check_still_says_the_install_failed(tmp_path, monkeypatch):
    monkeypatch.setattr(sample, "fetch_pr_shas", lambda *a, **k: ("base1", "head1"))
    monkeypatch.setattr(sample, "clone_commits", lambda *a, **k: Path("."))

    def boom(*args, **kwargs):
        raise RuntimeError("pytest would not install")

    monkeypatch.setattr(sample, "check_git_pr", boom)
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)
    written = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert written["reason"] == REASON_TEMPLATES["could_not_install"]


def test_the_record_carries_the_weak_signals(tmp_path, monkeypatch):
    monkeypatch.setattr(sample, "fetch_pr_shas", lambda *a, **k: ("base1", "head1"))
    monkeypatch.setattr(sample, "clone_commits", lambda *a, **k: Path("."))
    evidence = empty_evidence()
    evidence.weak_signals = ["ADDED_SKIPIF", "REMOVED_TEST"]
    monkeypatch.setattr(
        sample,
        "check_git_pr",
        lambda *a, **k: (
            Decision(verdict="PROVEN", notes=[], reason="A fixed sentence."),
            evidence,
        ),
    )
    out = tmp_path / "results"
    sample.run_case_01_sample(write_map(tmp_path), out, max_ran=20, timeout_minutes=1)
    written = json.loads((out / "raw" / "PR-01.json").read_text(encoding="utf-8"))
    assert written["weak_signals"] == ["ADDED_SKIPIF", "REMOVED_TEST"]
