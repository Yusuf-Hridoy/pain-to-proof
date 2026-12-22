"""Work out which tests a pull request added or changed, without running them.

Everything here reads source text only, with the standard library's `ast`.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import PurePosixPath

TEST_FOLDERS = {"tests", "test"}
NOT_TESTS = {"conftest.py", "__init__.py"}


def is_test_file(path: str) -> bool:
    """True for a Python file pytest would collect tests from."""
    parts = PurePosixPath(path.replace("\\", "/"))
    name = parts.name
    if not name.endswith(".py") or name in NOT_TESTS:
        return False
    if name.startswith("test_") or name.endswith("_test.py"):
        return True
    return any(folder in TEST_FOLDERS for folder in parts.parts[:-1])


def _test_id(name: str, class_name: str | None) -> str:
    return f"{class_name}::{name}" if class_name else name


def test_functions(source: str) -> dict[str, str]:
    """Map every test ID in the source to a text form of its whole definition.

    The text form includes the decorators, so a changed `parametrize` list
    counts as a changed test.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}

    found: dict[str, str] = {}

    def add(node: ast.FunctionDef | ast.AsyncFunctionDef, class_name: str | None) -> None:
        if node.name.startswith("test"):
            found[_test_id(node.name, class_name)] = ast.dump(node)

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            add(node, None)
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    add(child, node.name)
    return found


@dataclass(frozen=True)
class TestChanges:
    # Tells pytest this is data, not a test class, despite the name.
    __test__ = False

    new_or_changed: frozenset[str]
    removed: frozenset[str]


def find_test_changes(base_source: str | None, head_source: str) -> TestChanges:
    """Compare one test file's two versions. `None` means the file is new."""
    base = {} if base_source is None else test_functions(base_source)
    head = test_functions(head_source)

    new_or_changed = {
        test_id for test_id, body in head.items() if base.get(test_id) != body
    }
    removed = set(base) - set(head)
    return TestChanges(frozenset(new_or_changed), frozenset(removed))
