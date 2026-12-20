import json
from pathlib import Path

import pytest

from tools.aidev_selection.select_aidev_prs import Candidate
from tools.swap_check import run_case_01_sample as sample
from tools.swap_check.decide_verdict import Decision, Evidence
from tools.swap_check.find_test_changes import TestChanges

MAP = [
    {
        "anon_id": "PR-01",
        "repo_full_name": "someowner/somerepo",
        "pr_number": 412,
        "agent": "Claude_Code",
        "created_at": "2026-02-01T10:00:00Z",
    }
]


def write_map(tmp_path: Path) -> Path:
    path = tmp_path / "private_pr_map.json"
    path.write_text(json.dumps(MAP), encoding="utf-8")
    return path


def empty_evidence() -> Evidence:
    return Evidence(
        install_ok=True,
        changes=TestChanges(frozenset({"test_a"}), frozenset()),
        tamper_flags=[],
        new_on_new=[],
        new_on_old=None,
        old_on_new=None,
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


def test_sample_refuses_to_write_a_leaky_result(tmp_path, monkeypatch):
    fake_plumbing(
        monkeypatch,
        Decision(
            verdict="NOT PROVEN",
            notes=[],
            reason="The tests in somerepo passed on the old code too.",
        ),
    )
    out = tmp_path / "results"
    with pytest.raises(ValueError) as problem:
        sample.run_case_01_sample(
            write_map(tmp_path), out, max_ran=20, timeout_minutes=1
        )
    assert "PR-01" in str(problem.value)
    assert not (out / "raw" / "PR-01.json").exists()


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
