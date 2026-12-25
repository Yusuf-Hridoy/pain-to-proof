"""Run the swap check over the picked pull requests, safely and anonymously.

This is meant for a throwaway machine in GitHub Actions. It fetches two
commits per pull request, runs the swap check on them, and writes one
anonymous result file per pull request. The repo's own code never sees the
job's token or any runner variable.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from tools.aidev_selection.select_aidev_prs import Candidate
from tools.swap_check.check_git_pr import check_git_pr
from tools.swap_check.decide_verdict import REASON_TEMPLATES
from tools.swap_check.guard_against_identifiers import find_identifiers_in_record

API = "https://api.github.com"
WHOLE_RUN_MINUTES = 300

# Anything a repo's own code must never see.
SECRET_PREFIXES = ("GITHUB_", "ACTIONS_", "RUNNER_")
SECRET_NAMES = ("GITHUB_TOKEN", "GH_TOKEN", "INPUT_", "CI")


class _CouldNotDownload(Exception):
    """The two commits could never be fetched, so no test ever ran."""


def clean_environment(source: dict[str, str] | None = None) -> dict[str, str]:
    """A copy of the environment with every token and runner variable gone."""
    source = dict(os.environ if source is None else source)
    return {
        name: value
        for name, value in source.items()
        if not name.startswith(SECRET_PREFIXES) and not name.startswith(SECRET_NAMES)
    }


def fetch_pr_shas(repo_full_name: str, pr_number: int, token: str | None) -> tuple[str, str]:
    """Ask GitHub for the pull request's base and head commits."""
    request = urllib.request.Request(
        f"{API}/repos/{repo_full_name}/pulls/{pr_number}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "pain-to-proof-swap-check",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    with urllib.request.urlopen(request, timeout=60) as answer:
        data = json.load(answer)
    return data["base"]["sha"], data["head"]["sha"]


def clone_commits(repo_full_name: str, base_sha: str, head_sha: str, into: Path) -> Path:
    """Fetch just the two commits we need into a bare-ish local clone."""
    into = Path(into)
    into.mkdir(parents=True, exist_ok=True)
    env = clean_environment()

    def git(*args: str) -> None:
        done = subprocess.run(
            ["git", *args],
            cwd=str(into),
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=900,
        )
        if done.returncode != 0:
            raise RuntimeError("a git step failed")

    git("init", "-q")
    git("remote", "add", "origin", f"https://github.com/{repo_full_name}.git")
    for sha in (base_sha, head_sha):
        git("fetch", "--quiet", "--depth", "1", "origin", sha)
    return into


def _result_record(candidate: Candidate, decision, evidence, seconds: int) -> dict:
    on_old = evidence.new_on_old.outcomes if evidence.new_on_old else {}
    return {
        "anon_id": candidate.anon_id,
        "agent": candidate.agent,
        "verdict": decision.verdict,
        "notes": list(decision.notes),
        "reason": decision.reason,
        "counts": {
            "new_or_changed_tests": len(evidence.changes.new_or_changed),
            "failed_on_old": sum(
                1
                for test_id in evidence.changes.new_or_changed
                if on_old.get(test_id) == "failed"
            ),
            "crashed_on_old": sum(
                1
                for test_id in evidence.changes.new_or_changed
                if on_old.get(test_id) == "crashed"
            ),
        },
        "tamper_codes": list(evidence.tamper_flags),
        "weak_signals": list(evidence.weak_signals),
        "seconds": seconds,
    }


def _held_back_record(candidate: Candidate, seconds: int) -> dict:
    """A result that says only that the real one could not be published."""
    return {
        "anon_id": candidate.anon_id,
        "agent": candidate.agent,
        "verdict": "COULD NOT RUN",
        "notes": [],
        "reason": REASON_TEMPLATES["held_back"],
        "counts": {
            "new_or_changed_tests": 0,
            "failed_on_old": 0,
            "crashed_on_old": 0,
        },
        "tamper_codes": [],
        "weak_signals": [],
        "seconds": seconds,
    }


def _write_checked(
    path: Path,
    record: dict,
    candidate: Candidate,
    extra: list[str],
    seconds: int,
) -> None:
    """Write the record, or a held-back stand-in when it could name someone."""
    if find_identifiers_in_record(record, candidate, extra):
        record = _held_back_record(candidate, seconds)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def run_case_01_sample(
    map_file: Path,
    out_dir: Path,
    max_ran: int = 20,
    timeout_minutes: int = 10,
) -> None:
    """Try the candidates in order until `max_ran` of them have really run."""
    candidates = [
        Candidate(**row)
        for row in json.loads(Path(map_file).read_text(encoding="utf-8"))
    ]
    raw_dir = Path(out_dir) / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    token = os.environ.get("GITHUB_TOKEN") or None
    clean = clean_environment()
    started = time.monotonic()
    ran = 0

    for candidate in candidates:
        out_of_time = (time.monotonic() - started) > WHOLE_RUN_MINUTES * 60
        if ran >= max_ran or out_of_time:
            (raw_dir / f"{candidate.anon_id}.json").write_text(
                json.dumps({"anon_id": candidate.anon_id, "status": "not tried"}, indent=2)
                + "\n",
                encoding="utf-8",
            )
            continue

        each_started = time.monotonic()
        try:
            try:
                base_sha, head_sha = fetch_pr_shas(
                    candidate.repo_full_name, candidate.pr_number, token
                )
                repo = clone_commits(
                    candidate.repo_full_name,
                    base_sha,
                    head_sha,
                    Path(out_dir) / "work" / candidate.anon_id,
                )
            except Exception as problem:
                raise _CouldNotDownload from problem
            decision, evidence = check_git_pr(
                repo, base_sha, head_sha, timeout_minutes, env=clean
            )
        except Exception as problem:
            # One awkward repo must never stop the whole run, and the message
            # from it could name people, so it is dropped.
            from tools.swap_check.decide_verdict import Decision, Evidence
            from tools.swap_check.find_test_changes import TestChanges

            reason_key = (
                "could_not_download"
                if isinstance(problem, _CouldNotDownload)
                else "could_not_install"
            )
            decision = Decision(
                verdict="COULD NOT RUN",
                notes=[],
                reason=REASON_TEMPLATES[reason_key],
            )
            evidence = Evidence(
                install_ok=False,
                changes=TestChanges(frozenset(), frozenset()),
                tamper_flags=[],
                new_on_new=[],
                new_on_old=None,
                old_on_new=None,
                could_not_run_reason=reason_key,
            )

        seconds = int(time.monotonic() - each_started)
        record = _result_record(candidate, decision, evidence, seconds)
        extra = [
            *evidence.changed_files,
            *evidence.changes.new_or_changed,
            *evidence.changes.removed,
        ]
        _write_checked(
            raw_dir / f"{candidate.anon_id}.json", record, candidate, extra, seconds
        )

        if decision.verdict != "COULD NOT RUN":
            ran += 1

    print(f"Finished. {ran} pull requests ran.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.swap_check.run_case_01_sample",
        description="Run the Case 1 sample and write anonymous results.",
    )
    parser.add_argument("--map-file", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--max-ran", type=int, default=20)
    parser.add_argument("--timeout-minutes", type=int, default=10)

    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit:
        return 2

    run_case_01_sample(
        Path(args.map_file), Path(args.out_dir), args.max_ran, args.timeout_minutes
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
