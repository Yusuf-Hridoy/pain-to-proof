"""The swap check itself, on two folder trees.

Given the old code and the new code as plain folders, this runs the tests
three ways and reports one verdict. It knows nothing about git, so the bug
zoo can test it with ordinary folders.
"""

from __future__ import annotations

import shutil
import tempfile
import time
from pathlib import Path

from tools.swap_check.decide_verdict import Decision, Evidence, decide_verdict
from tools.swap_check.find_tamper_flags import find_tamper_flags
from tools.swap_check.find_test_changes import TestChanges, find_test_changes, is_test_file
from tools.swap_check.run_pytest_safely import RunResult, run_pytest_safely

SKIP_FOLDERS = {".git", "__pycache__", ".venv", "node_modules", ".pytest_cache"}


def _python_files(tree: Path) -> set[str]:
    found = set()
    for path in tree.rglob("*.py"):
        parts = path.relative_to(tree).parts
        if any(part in SKIP_FOLDERS for part in parts):
            continue
        found.add("/".join(parts))
    return found


def _read(tree: Path, relative: str) -> str | None:
    path = tree / relative
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8", errors="replace")


def changed_test_files(base_tree: Path, head_tree: Path) -> list[str]:
    """Test files that the change added or edited, in a fixed order."""
    names = _python_files(base_tree) | _python_files(head_tree)
    changed = []
    for name in sorted(names):
        if not is_test_file(name):
            continue
        head_source = _read(head_tree, name)
        if head_source is None:
            continue
        if _read(base_tree, name) != head_source:
            changed.append(name)
    return changed


def _copy_tree(source: Path, target: Path) -> None:
    shutil.copytree(
        source,
        target,
        ignore=shutil.ignore_patterns(*SKIP_FOLDERS),
        dirs_exist_ok=True,
    )


def _old_code_with_new_tests(base_tree: Path, head_tree: Path, files: list[str], into: Path) -> Path:
    tree = into / "old_code_new_tests"
    _copy_tree(base_tree, tree)
    for name in files:
        target = tree / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(head_tree / name, target)
    return tree


def _new_code_with_old_tests(
    base_tree: Path, head_tree: Path, files: list[str], into: Path
) -> tuple[Path, list[str]]:
    tree = into / "new_code_old_tests"
    _copy_tree(head_tree, tree)
    kept: list[str] = []
    for name in files:
        source = base_tree / name
        target = tree / name
        if source.is_file():
            shutil.copy2(source, target)
            kept.append(name)
        elif target.is_file():
            # The file is new in this change, so it is not an old test.
            target.unlink()
    old_files = sorted(
        name
        for name in _python_files(base_tree)
        if is_test_file(name) and (name in kept or name not in files)
    )
    return tree, old_files


def check_two_trees(
    base_tree: Path,
    head_tree: Path,
    python_for_base: str,
    python_for_head: str,
    timeout_s: int,
    install_ok: bool = True,
    env: dict[str, str] | None = None,
) -> tuple[Decision, Evidence]:
    """Run the swap check on two folders and return the verdict and evidence."""
    base_tree = Path(base_tree)
    head_tree = Path(head_tree)
    files = changed_test_files(base_tree, head_tree)

    changes = TestChanges(frozenset(), frozenset())
    tamper_flags: set[str] = set()
    for name in files:
        file_changes = find_test_changes(_read(base_tree, name), _read(head_tree, name) or "")
        changes = TestChanges(
            changes.new_or_changed | file_changes.new_or_changed,
            changes.removed | file_changes.removed,
        )
        tamper_flags.update(
            find_tamper_flags(_read(base_tree, name), _read(head_tree, name) or "")
        )

    # Removed test files are a tamper on their own.
    for name in sorted(_python_files(base_tree)):
        if is_test_file(name) and not (head_tree / name).is_file():
            tamper_flags.add("REMOVED_TEST")

    new_on_new: list[RunResult] = []
    new_on_old: RunResult | None = None
    old_on_new: RunResult | None = None
    old_on_old: RunResult | None = None

    deadline = time.monotonic() + timeout_s

    def left() -> int:
        return max(1, int(deadline - time.monotonic()))

    if files:
        with tempfile.TemporaryDirectory() as hold:
            into = Path(hold)
            for _ in range(2):
                new_on_new.append(
                    run_pytest_safely(head_tree, files, python_for_head, left(), env)
                )
            old_tree = _old_code_with_new_tests(base_tree, head_tree, files, into)
            new_on_old = run_pytest_safely(
                old_tree, files, python_for_base, left(), env
            )

            new_tree, old_files = _new_code_with_old_tests(
                base_tree, head_tree, files, into
            )
            if old_files:
                # The before picture: the old tests on the old code. Without it
                # a test that was already broken looks like a new regression.
                old_on_old = run_pytest_safely(
                    base_tree, old_files, python_for_base, left(), env
                )
                old_on_new = run_pytest_safely(
                    new_tree, old_files, python_for_head, left(), env
                )

    evidence = Evidence(
        install_ok=install_ok,
        changes=changes,
        tamper_flags=sorted(tamper_flags),
        new_on_new=new_on_new,
        new_on_old=new_on_old,
        old_on_new=old_on_new,
        old_on_old=old_on_old,
        changed_files=list(files),
    )
    return decide_verdict(evidence), evidence
