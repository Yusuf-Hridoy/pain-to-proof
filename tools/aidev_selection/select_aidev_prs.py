"""Pick the AI bug-fix pull requests this study checks, in a fixed order.

The dataset is public (Hugging Face `hao-li/AIDev`, CC BY 4.0) and this reads
it with DuckDB, pinned to one revision so the same command gives the same
list to anyone. It reads data only: no repository code is downloaded or run.

    python -m tools.aidev_selection.select_aidev_prs --out private_pr_map.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import duckdb

from tools.swap_check.find_test_changes import is_test_file

DATASET = "hao-li/AIDev"
DATASET_REVISION = "b8dc67df93e7c11f6f20c84129db7232eb1ec253"

FIRST_DAY = "2026-01-01"
LAST_DAY = "2026-03-31"

FIX_WORDS = re.compile(r"\b(fix|fixes|fixed|bug|bugfix)\b", re.IGNORECASE)
DOCS_WORDS = re.compile(r"\b(typo|typos|doc|docs|readme|comment|comments)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Candidate:
    anon_id: str
    repo_full_name: str
    pr_number: int
    agent: str
    created_at: str


@dataclass
class TablePaths:
    pull_requests: str
    repositories: str
    changed_files: str


def dataset_paths(revision: str = DATASET_REVISION) -> TablePaths:
    """The three tables this selection needs, pinned to one dataset revision."""
    root = f"hf://datasets/{DATASET}@{revision}"
    return TablePaths(
        pull_requests=f"{root}/all_pull_request.parquet",
        repositories=f"{root}/all_repository.parquet",
        changed_files=f"{root}/pr_commit_details.parquet",
    )


def order_key(repo_full_name: str, pr_number: int) -> str:
    """The fixed order anyone can reproduce."""
    return hashlib.sha256(f"{repo_full_name}#{pr_number}".encode()).hexdigest()


def _title_is_a_bug_fix(title: str) -> bool:
    if not title or not FIX_WORDS.search(title):
        return False
    # A fix to a typo, a comment or the docs is not a code bug fix.
    return not DOCS_WORDS.search(title)


def _changes_code_and_tests(filenames: list[str | None]) -> bool:
    # The dataset holds some rows with no file name at all.
    names = [name for name in filenames if name]
    has_test = any(is_test_file(name) for name in names)
    has_code = any(name.endswith(".py") and not is_test_file(name) for name in names)
    return has_test and has_code


def select_candidates(paths: TablePaths, limit: int = 60) -> list[Candidate]:
    """Merged Python bug-fix PRs that touch both code and tests, in order."""
    con = duckdb.connect()
    # Only a remote read needs the network extension. Local files, as in the
    # tests, must work on a machine with no network at all.
    if any(
        path.startswith("hf://")
        for path in (paths.pull_requests, paths.repositories, paths.changed_files)
    ):
        con.execute("INSTALL httpfs; LOAD httpfs;")

    query = """
        SELECT
            r.full_name AS repo_full_name,
            pr.number AS pr_number,
            pr.agent AS agent,
            pr.created_at AS created_at,
            pr.title AS title,
            list(DISTINCT f.filename) AS filenames
        FROM read_parquet($pull_requests) pr
        JOIN read_parquet($repositories) r
            ON CAST(pr.repo_id AS BIGINT) = r.id
        JOIN read_parquet($changed_files) f
            ON f.pr_id = pr.id
        WHERE pr.merged_at IS NOT NULL
          AND substr(pr.created_at, 1, 10) BETWEEN $first_day AND $last_day
          AND lower(r.language) = 'python'
          AND regexp_matches(pr.title, '(?i)\\b(fix|fixes|fixed|bug|bugfix)\\b')
        GROUP BY 1, 2, 3, 4, 5
    """
    rows = con.execute(
        query,
        {
            "pull_requests": paths.pull_requests,
            "repositories": paths.repositories,
            "changed_files": paths.changed_files,
            "first_day": FIRST_DAY,
            "last_day": LAST_DAY,
        },
    ).fetchall()

    kept = []
    for repo_full_name, pr_number, agent, created_at, title, filenames in rows:
        if not _title_is_a_bug_fix(title):
            continue
        if not _changes_code_and_tests(list(filenames)):
            continue
        kept.append((repo_full_name, int(pr_number), agent, created_at))

    kept.sort(key=lambda row: order_key(row[0], row[1]))

    return [
        Candidate(
            anon_id=f"PR-{position:02d}",
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            agent=agent or "unknown",
            created_at=created_at,
        )
        for position, (repo_full_name, pr_number, agent, created_at) in enumerate(
            kept[:limit], start=1
        )
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.aidev_selection.select_aidev_prs",
        description="Pick AI bug-fix pull requests from the public AIDev dataset.",
    )
    parser.add_argument("--out", required=True, help="where to write the list")
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--pull-requests", default=None)
    parser.add_argument("--repositories", default=None)
    parser.add_argument("--changed-files", default=None)

    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit:
        return 2

    given = (args.pull_requests, args.repositories, args.changed_files)
    paths = (
        TablePaths(*given) if all(given) else dataset_paths()
    )

    picked = select_candidates(paths, limit=args.limit)
    Path(args.out).write_text(
        json.dumps([asdict(c) for c in picked], indent=2) + "\n", encoding="utf-8"
    )
    # Names never go to the screen or into a log.
    print(f"Picked {len(picked)} candidate PRs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
