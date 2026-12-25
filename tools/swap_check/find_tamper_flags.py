"""Spot test changes that weaken the tests instead of proving a fix.

This reads source text only. It never runs anything.
"""

from __future__ import annotations

import ast

from tools.swap_check.find_test_changes import find_test_changes, test_functions

# A strong signal decides the verdict. A weak one is only shown as a note,
# because honest pull requests rename, tidy and conditionally skip tests.
STRONG_TAMPER_CODES = ("ADDED_SKIP", "ALWAYS_TRUE_ASSERT", "REMOVED_FAILING_TEST")
WEAK_TAMPER_CODES = ("REMOVED_TEST", "FEWER_ASSERTS", "ADDED_SKIPIF")

TAMPER_CODES = STRONG_TAMPER_CODES + WEAK_TAMPER_CODES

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


def _skip_kind(name: str) -> str | None:
    """"strong" for an unconditional skip, "weak" for a conditional one."""
    pieces = name.split(".")
    last = pieces[-1]
    if "pytest" in pieces:
        if last in ("skip", "xfail"):
            return "strong"
        if last == "skipif":
            return "weak"
        return None
    if "unittest" in pieces and last.startswith("skip"):
        return "strong" if last == "skip" else "weak"
    if last.startswith("skip") and "mark" not in pieces:
        # A bare @skip or @skipUnless from `from unittest import skip`.
        return "strong" if last == "skip" else "weak"
    return None


def _marker_skip_kind(node: ast.AST) -> str | None:
    kinds = [_skip_kind(name) for name in _decorator_names(node)]
    if "strong" in kinds:
        return "strong"
    if "weak" in kinds:
        return "weak"
    return None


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


def _skipping_tests(tree: ast.Module | None) -> dict[str, str]:
    """Each skipped test, with "strong" or "weak" for the kind of skip."""
    if tree is None:
        return {}
    found: dict[str, str] = {}

    def look(node, class_name: str | None) -> None:
        if not node.name.startswith("test"):
            return
        test_id = f"{class_name}::{node.name}" if class_name else node.name
        kind = "strong" if _calls_skip(node) else _marker_skip_kind(node)
        if kind:
            found[test_id] = kind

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

    base_skips = _skipping_tests(base_tree)
    for test_id, kind in _skipping_tests(head_tree).items():
        was = base_skips.get(test_id)
        if was == kind or was == "strong":
            continue
        flags.add("ADDED_SKIP" if kind == "strong" else "ADDED_SKIPIF")

    if base_source is not None and _count_checks(head_tree) < _count_checks(base_tree):
        flags.add("FEWER_ASSERTS")

    if _always_true_assert_in(head_tree, changes.new_or_changed):
        flags.add("ALWAYS_TRUE_ASSERT")

    return sorted(flags)
