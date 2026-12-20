"""Spot test changes that weaken the tests instead of proving a fix.

This reads source text only. It never runs anything.
"""

from __future__ import annotations

import ast

from tools.swap_check.find_test_changes import find_test_changes, test_functions

TAMPER_CODES = (
    "REMOVED_TEST",
    "ADDED_SKIP",
    "FEWER_ASSERTS",
    "ALWAYS_TRUE_ASSERT",
)

SKIP_MARKER_NAMES = {"skip", "skipif", "xfail"}
SKIP_CALL_NAMES = {"skip", "xfail"}


def _parse(source: str | None) -> ast.Module | None:
    if source is None:
        return None
    try:
        return ast.parse(source)
    except SyntaxError:
        return None


def _decorator_names(node: ast.AST) -> list[str]:
    names: list[str] = []
    for decorator in getattr(node, "decorator_list", []):
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        parts: list[str] = []
        while isinstance(target, ast.Attribute):
            parts.append(target.attr)
            target = target.value
        if isinstance(target, ast.Name):
            parts.append(target.id)
        names.append(".".join(reversed(parts)))
    return names


def _has_skip_marker(node: ast.AST) -> bool:
    for name in _decorator_names(node):
        pieces = name.split(".")
        last = pieces[-1]
        if "pytest" in pieces and last in SKIP_MARKER_NAMES:
            return True
        if "unittest" in pieces and last.startswith("skip"):
            return True
        if last.startswith("skip") and "mark" not in pieces and "pytest" not in pieces:
            # A bare @skip or @skipUnless from `from unittest import skip`.
            return True
    return False


def _calls_skip(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        target = child.func
        if isinstance(target, ast.Attribute) and target.attr in SKIP_CALL_NAMES:
            holder = target.value
            if isinstance(holder, ast.Name) and holder.id == "pytest":
                return True
    return False


def _skipping_tests(tree: ast.Module | None) -> set[str]:
    if tree is None:
        return set()
    found: set[str] = set()

    def look(node, class_name: str | None) -> None:
        if not node.name.startswith("test"):
            return
        test_id = f"{class_name}::{node.name}" if class_name else node.name
        if _has_skip_marker(node) or _calls_skip(node):
            found.add(test_id)

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            look(node, None)
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    look(child, node.name)
    return found


def _count_checks(tree: ast.Module | None) -> int:
    """Count assert statements plus self.assert* and pytest.raises calls."""
    if tree is None:
        return 0
    total = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            total += 1
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            attribute = node.func
            holder = attribute.value
            if attribute.attr.startswith("assert") and isinstance(holder, ast.Name):
                total += 1
            elif attribute.attr == "raises" and isinstance(holder, ast.Name):
                if holder.id == "pytest":
                    total += 1
        elif isinstance(node, ast.withitem):
            total += 0
    return total


def _is_always_true(node: ast.expr) -> bool:
    if isinstance(node, ast.Constant):
        return bool(node.value)
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
        return any(_is_always_true(value) for value in node.values)
    return False


def _always_true_assert_in(tree: ast.Module | None, test_ids: frozenset[str]) -> bool:
    if tree is None:
        return False

    def look(node, class_name: str | None) -> bool:
        test_id = f"{class_name}::{node.name}" if class_name else node.name
        if test_id not in test_ids:
            return False
        return any(
            isinstance(child, ast.Assert) and _is_always_true(child.test)
            for child in ast.walk(node)
        )

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if look(node, None):
                return True
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if look(child, node.name):
                        return True
    return False


def find_tamper_flags(base_source: str | None, head_source: str) -> list[str]:
    """Sorted tamper codes for one test file's two versions."""
    base_tree = _parse(base_source)
    head_tree = _parse(head_source)
    if head_tree is None:
        return []
    if base_source is not None and base_tree is None:
        return []

    flags: set[str] = set()
    changes = find_test_changes(base_source, head_source)

    if changes.removed:
        flags.add("REMOVED_TEST")

    if _skipping_tests(head_tree) - _skipping_tests(base_tree):
        flags.add("ADDED_SKIP")

    if base_source is not None and _count_checks(head_tree) < _count_checks(base_tree):
        flags.add("FEWER_ASSERTS")

    if _always_true_assert_in(head_tree, changes.new_or_changed):
        flags.add("ALWAYS_TRUE_ASSERT")

    return sorted(flags)
