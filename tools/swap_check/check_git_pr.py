"""Run the swap check on a real pull request, given a repo and two commits.

    python -m tools.swap_check.check_git_pr --repo PATH --base SHA --head SHA

This checks out both commits as git worktrees, installs each into its own
virtual environment, runs the swap check, and always removes the worktrees.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.swap_check.check_two_trees import check_two_trees
from tools.swap_check.decide_verdict import Decision, Evidence, REASON_TEMPLATES
from tools.swap_check.find_test_changes import TestChanges
from tools.swap_check.install_project import install_project


def _could_not_run(reason_key: str) -> tuple[Decision, Evidence]:
    """A result for a pull request the check never got to run."""
    return (
        Decision(verdict="COULD NOT RUN", notes=[], reason=REASON_TEMPLATES[reason_key]),
        Evidence(
            install_ok=False,
            changes=TestChanges(frozenset(), frozenset()),
            tamper_flags=[],
            new_on_new=[],
            new_on_old=None,
            old_on_new=None,
            could_not_run_reason=reason_key,
        ),
    )


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        errors="replace",
    )


def _remove_worktree(repo: Path, path: Path) -> None:
    _git(repo, "worktree", "remove", "--force", str(path))
    _git(repo, "worktree", "prune")


def check_git_pr(
    repo: Path,
    base_sha: str,
    head_sha: str,
    timeout_minutes: int = 10,
    env: dict[str, str] | None = None,
) -> tuple[Decision, Evidence]:
    """Swap-check one pull request. Never leaves a worktree behind.

    `env` replaces the environment of every pip and pytest process, so the
    repo's own code never sees the caller's secrets.
    """
    repo = Path(repo)
    timeout_s = timeout_minutes * 60

    with tempfile.TemporaryDirectory() as hold:
        area = Path(hold)
        base_tree = area / "base_tree"
        head_tree = area / "head_tree"
        made: list[Path] = []
        try:
            for tree, sha in ((base_tree, base_sha), (head_tree, head_sha)):
                done = _git(repo, "worktree", "add", "--detach", str(tree), sha)
                if done.returncode != 0:
                    return _could_not_run("could_not_install")
                made.append(tree)

            base_install = install_project(base_tree, area / "base_venv", timeout_s, env)
            head_install = install_project(head_tree, area / "head_venv", timeout_s, env)
            install_ok = base_install.ok and head_install.ok

            return check_two_trees(
                base_tree,
                head_tree,
                base_install.python,
                head_install.python,
                timeout_s=timeout_s,
                install_ok=install_ok,
                env=env,
            )
        finally:
            for tree in made:
                _remove_worktree(repo, tree)


def _as_json(decision: Decision, evidence: Evidence) -> dict:
    return {
        "verdict": decision.verdict,
        "reason": decision.reason,
        "notes": decision.notes,
        "tamper_codes": evidence.tamper_flags,
        "counts": {
            "new_or_changed_tests": len(evidence.changes.new_or_changed),
            "failed_on_old": sum(
                1
                for test_id in evidence.changes.new_or_changed
                if evidence.new_on_old
                and evidence.new_on_old.outcomes.get(test_id) == "failed"
            ),
            "crashed_on_old": sum(
                1
                for test_id in evidence.changes.new_or_changed
                if evidence.new_on_old
                and evidence.new_on_old.outcomes.get(test_id) == "crashed"
            ),
        },
    }


def _print_block(result: dict) -> None:
    print(f"Verdict: {result['verdict']}")
    print(f"Why: {result['reason']}")
    if result["notes"]:
        print("Also true: " + ", ".join(result["notes"]))
    if result["tamper_codes"]:
        print("Tamper flags: " + ", ".join(result["tamper_codes"]))
    counts = result["counts"]
    print(f"New or changed tests: {counts['new_or_changed_tests']}")
    print(f"Of those, failed on the old code: {counts['failed_on_old']}")
    print(f"Of those, crashed on the old code: {counts['crashed_on_old']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.swap_check.check_git_pr",
        description="Does this pull request's tests prove its fix?",
    )
    parser.add_argument("--repo", required=True, help="path to the git repo")
    parser.add_argument("--base", required=True, help="commit before the change")
    parser.add_argument("--head", required=True, help="commit with the change")
    parser.add_argument("--timeout-minutes", type=int, default=10)
    parser.add_argument("--json-out", default=None, help="write the result here")

    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit:
        return 2

    decision, evidence = check_git_pr(
        Path(args.repo), args.base, args.head, args.timeout_minutes
    )
    result = _as_json(decision, evidence)
    _print_block(result)
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
