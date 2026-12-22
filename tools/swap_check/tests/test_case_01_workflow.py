"""Checks on the Case 01 workflow file that keep the run safe and honest."""

from pathlib import Path

import yaml

WORKFLOW = Path(".github/workflows/run_case_01_swap_check.yml")


def workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def steps_of(job_name: str) -> list[dict]:
    return workflow()["jobs"][job_name]["steps"]


def test_the_text_check_runs_after_git_add_and_before_git_commit():
    scripts = [step.get("run", "") for step in steps_of("open_results_pr")]
    commit_script = next(
        script
        for script in scripts
        if "git add" in script and "git commit" in script
    )
    after_add = commit_script.index("git add")
    before_commit = commit_script.index("git commit")
    check = commit_script.index("check_repo_text --require-words")
    assert after_add < check < before_commit


def test_the_text_check_step_can_see_the_forbidden_words():
    step = next(
        step
        for step in steps_of("open_results_pr")
        if "check_repo_text --require-words" in step.get("run", "")
    )
    assert "FORBIDDEN_WORDS" in step.get("env", {})
