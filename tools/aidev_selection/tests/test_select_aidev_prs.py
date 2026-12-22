import hashlib
import json
from pathlib import Path

import duckdb
import pytest

from tools.aidev_selection.select_aidev_prs import (
    TablePaths,
    main as run_cli,
    select_candidates,
)


def write_parquet(path: Path, rows: list[dict]) -> str:
    """Write a tiny parquet file shaped like the real AIDev table."""
    con = duckdb.connect()
    columns = list(rows[0])
    values = ", ".join(
        "("
        + ", ".join(
            "NULL" if row[name] is None else
            str(row[name]) if isinstance(row[name], (int, float)) else
            "'" + str(row[name]).replace("'", "''") + "'"
            for name in columns
        )
        + ")"
        for row in rows
    )
    names = ", ".join(columns)
    con.execute(
        f"COPY (SELECT * FROM (VALUES {values}) AS t({names})) "
        f"TO '{path.as_posix()}' (FORMAT PARQUET)"
    )
    return path.as_posix()


def pr_row(pr_id, number, title, agent="Claude_Code", created="2026-02-01T10:00:00Z",
           merged="2026-02-02T10:00:00Z", repo_id=1):
    return {
        "id": pr_id,
        "number": number,
        "title": title,
        "agent": agent,
        "created_at": created,
        "merged_at": merged,
        "repo_id": repo_id,
    }


def file_row(pr_id, filename):
    return {"pr_id": pr_id, "filename": filename}


def repo_row(repo_id, full_name, language="Python"):
    return {"id": repo_id, "full_name": full_name, "language": language}


@pytest.fixture
def fixtures(tmp_path):
    def build(prs, files, repos):
        return TablePaths(
            pull_requests=write_parquet(tmp_path / "pr.parquet", prs),
            repositories=write_parquet(tmp_path / "repo.parquet", repos),
            changed_files=write_parquet(tmp_path / "files.parquet", files),
        )

    return build


GOOD_FILES = ["src/cart.py", "tests/test_cart.py"]


def test_only_merged_python_fix_prs_in_date_range_are_picked(fixtures):
    prs = [
        pr_row(1, 101, "Fix the total"),
        pr_row(2, 102, "Fix the total", merged=None),
        pr_row(3, 103, "Fix the total", created="2025-12-31T10:00:00Z"),
        pr_row(4, 104, "Fix the total", created="2026-04-01T10:00:00Z"),
        pr_row(5, 105, "Fix the total", repo_id=2),
        pr_row(6, 106, "Add a new report"),
    ]
    files = [file_row(pr["id"], name) for pr in prs for name in GOOD_FILES]
    repos = [repo_row(1, "owner/python-repo"), repo_row(2, "owner/js-repo", "JavaScript")]
    picked = select_candidates(fixtures(prs, files, repos))
    assert [c.pr_number for c in picked] == [101]


def test_needs_both_a_test_file_and_a_code_file(fixtures):
    prs = [pr_row(1, 101, "Fix it"), pr_row(2, 102, "Fix it"), pr_row(3, 103, "Fix it")]
    files = (
        [file_row(1, name) for name in GOOD_FILES]
        + [file_row(2, "tests/test_cart.py")]
        + [file_row(3, "src/cart.py")]
    )
    picked = select_candidates(fixtures(prs, files, [repo_row(1, "owner/repo")]))
    assert [c.pr_number for c in picked] == [101]


def test_docs_only_title_is_skipped(fixtures):
    prs = [
        pr_row(1, 101, "Fix a typo in the README"),
        pr_row(2, 102, "Fix docs for the cart"),
        pr_row(3, 103, "Fix the cart total"),
    ]
    files = [file_row(pr["id"], name) for pr in prs for name in GOOD_FILES]
    picked = select_candidates(fixtures(prs, files, [repo_row(1, "owner/repo")]))
    assert [c.pr_number for c in picked] == [103]


def test_order_is_fixed_by_hash_and_ids_are_sequential(fixtures):
    prs = [pr_row(n, 100 + n, "Fix bug number " + str(n)) for n in range(1, 6)]
    files = [file_row(pr["id"], name) for pr in prs for name in GOOD_FILES]
    paths = fixtures(prs, files, [repo_row(1, "owner/repo")])

    first = select_candidates(paths)
    second = select_candidates(paths)
    assert [c.pr_number for c in first] == [c.pr_number for c in second]
    assert [c.anon_id for c in first] == ["PR-01", "PR-02", "PR-03", "PR-04", "PR-05"]

    def key(candidate):
        return hashlib.sha256(
            f"{candidate.repo_full_name}#{candidate.pr_number}".encode()
        ).hexdigest()

    assert [key(c) for c in first] == sorted(key(c) for c in first)


def test_limit_caps_the_list(fixtures):
    prs = [pr_row(n, 100 + n, "Fix bug " + str(n)) for n in range(1, 11)]
    files = [file_row(pr["id"], name) for pr in prs for name in GOOD_FILES]
    picked = select_candidates(fixtures(prs, files, [repo_row(1, "owner/repo")]), limit=3)
    assert len(picked) == 3


def test_cli_prints_count_not_names(fixtures, tmp_path, capsys):
    prs = [pr_row(1, 101, "Fix the cart total")]
    files = [file_row(1, name) for name in GOOD_FILES]
    paths = fixtures(prs, files, [repo_row(1, "owner/secret-repo")])
    out = tmp_path / "private_pr_map.json"
    code = run_cli(
        [
            "--out",
            str(out),
            "--pull-requests",
            paths.pull_requests,
            "--repositories",
            paths.repositories,
            "--changed-files",
            paths.changed_files,
        ]
    )
    printed = capsys.readouterr().out
    assert code == 0
    assert "Picked 1 candidate PRs." in printed
    assert "secret-repo" not in printed and "101" not in printed
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written[0]["repo_full_name"] == "owner/secret-repo"


def test_a_missing_filename_does_not_stop_the_selection(fixtures):
    prs = [pr_row(1, 101, "Fix the cart total")]
    files = [file_row(1, None)] + [file_row(1, name) for name in GOOD_FILES]
    picked = select_candidates(fixtures(prs, files, [repo_row(1, "owner/repo")]))
    assert [c.pr_number for c in picked] == [101]


def test_local_files_do_not_load_the_network_extension(tmp_path, fixtures, monkeypatch):
    from tools.aidev_selection import select_aidev_prs as selection

    asked: list[str] = []
    real_connect = duckdb.connect

    class Watched:
        def __init__(self, inner):
            self._inner = inner

        def execute(self, sql, *args, **kwargs):
            asked.append(sql)
            return self._inner.execute(sql, *args, **kwargs)

    monkeypatch.setattr(selection.duckdb, "connect", lambda: Watched(real_connect()))
    paths = fixtures(
        [pr_row(1, 101, "Fix the total")],
        [file_row(1, name) for name in GOOD_FILES],
        [repo_row(1, "someowner/somerepo")],
    )
    select_candidates(paths)
    assert not any("httpfs" in sql for sql in asked)


def test_dataset_paths_load_the_network_extension(monkeypatch):
    from tools.aidev_selection import select_aidev_prs as selection

    asked: list[str] = []

    class Stopped:
        def execute(self, sql, *args, **kwargs):
            asked.append(sql)
            if "httpfs" in sql:
                return self
            raise RuntimeError("no network in a test")

    monkeypatch.setattr(selection.duckdb, "connect", Stopped)
    with pytest.raises(RuntimeError):
        select_candidates(selection.dataset_paths())
    assert any("httpfs" in sql for sql in asked)
