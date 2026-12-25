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


def test_no_run_block_pastes_an_input_into_the_shell():
    for job in workflow()["jobs"].values():
        for step in job["steps"]:
            assert "${{ inputs." not in step.get("run", "")


def test_the_inputs_reach_the_scripts_as_environment_variables():
    scripts = [step for step in steps_of("run") if "run" in step]
    using = [
        step
        for step in scripts
        if "$MAX_RAN" in step["run"] or "$TIMEOUT_MINUTES" in step["run"]
    ]
    assert using
    for step in using:
        env = step.get("env", {})
        if "$MAX_RAN" in step["run"]:
            assert env.get("MAX_RAN") == "${{ inputs.max_ran }}"
        if "$TIMEOUT_MINUTES" in step["run"]:
            assert env.get("TIMEOUT_MINUTES") == "${{ inputs.timeout_minutes }}"


def test_cleanup_step_keeps_first_run():
    cleanup = [
        step["run"]
        for step in steps_of("run")
        if "run" in step and "rm -rf" in step["run"]
    ]
    assert cleanup
    for script in cleanup:
        for line in script.splitlines():
            if "rm -rf" in line:
                assert "first_run" not in line


def test_the_summary_is_built_against_the_first_run():
    scripts = [step.get("run", "") for step in steps_of("run")]
    assert any(
        "--first-run-summary "
        "cases/01-green-checks-prove-nothing/results/first_run/summary.json" in script
        for script in scripts
    )
