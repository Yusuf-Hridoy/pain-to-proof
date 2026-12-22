import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tools.swap_check.check_git_pr import check_git_pr, main as run_cli

ZOO = Path(__file__).parent / "bug_zoo"


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    )
    return done.stdout


def build_repo_from_zoo(tmp_path: Path, case: str) -> tuple[Path, str, str]:
    """A git repo whose first commit is the zoo case's base, second its head."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "test@example.org")
    git(repo, "config", "user.name", "Test")

    def put(side: str) -> str:
        for item in repo.iterdir():
            if item.name == ".git":
                continue
            shutil.rmtree(item) if item.is_dir() else item.unlink()
        shutil.copytree(ZOO / case / side, repo, dirs_exist_ok=True)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", side)
        return git(repo, "rev-parse", "HEAD").strip()

    return repo, put("base"), put("head")


@pytest.mark.slow
def test_git_pr_proven_from_zoo(tmp_path):
    repo, base, head = build_repo_from_zoo(tmp_path, "proven")
    decision, _ = check_git_pr(repo, base, head, timeout_minutes=3)
    assert decision.verdict == "PROVEN"


@pytest.mark.slow
def test_git_pr_not_proven_from_zoo(tmp_path):
    repo, base, head = build_repo_from_zoo(tmp_path, "not_proven")
    decision, _ = check_git_pr(repo, base, head, timeout_minutes=3)
    assert decision.verdict == "NOT PROVEN"


@pytest.mark.slow
def test_broken_setup_gives_could_not_run(tmp_path):
    repo, base, head = build_repo_from_zoo(tmp_path, "proven")
    bad = (
        "[project]\n"
        'name = "zoo-broken"\n'
        'version = "0.1.0"\n'
        'dependencies = ["this-package-cannot-exist-9fk3j2"]\n'
    )
    (repo / "pyproject.toml").write_text(bad, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "broken setup")
    head = git(repo, "rev-parse", "HEAD").strip()
    decision, _ = check_git_pr(repo, base, head, timeout_minutes=3)
    assert decision.verdict == "COULD NOT RUN"
    assert "could not be installed" in decision.reason


@pytest.mark.slow
def test_worktrees_are_cleaned_up(tmp_path):
    repo, base, head = build_repo_from_zoo(tmp_path, "proven")
    check_git_pr(repo, base, head, timeout_minutes=3)
    listed = [line for line in git(repo, "worktree", "list").splitlines() if line.strip()]
    assert len(listed) == 1


@pytest.mark.slow
def test_cli_prints_verdict_and_writes_json(tmp_path, capsys):
    repo, base, head = build_repo_from_zoo(tmp_path, "proven")
    out_file = tmp_path / "result.json"
    code = run_cli(
        [
            "--repo",
            str(repo),
            "--base",
            base,
            "--head",
            head,
            "--timeout-minutes",
            "3",
            "--json-out",
            str(out_file),
        ]
    )
    printed = capsys.readouterr().out
    assert code == 0
    assert "PROVEN" in printed
    written = json.loads(out_file.read_text(encoding="utf-8"))
    assert written["verdict"] == "PROVEN"


def test_cli_rejects_missing_arguments():
    assert run_cli(["--repo", "."]) == 2
