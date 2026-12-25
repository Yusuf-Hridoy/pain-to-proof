from tools.swap_check.find_tamper_flags import TAMPER_CODES, find_tamper_flags

BASE = "def test_a():\n    assert add(1, 2) == 3\n"
HEAD_WITH_SKIP = (
    "import pytest\n\n"
    "@pytest.mark.skip(reason='later')\n"
    "def test_a():\n    assert add(1, 2) == 3\n"
)


def test_added_skip_marker_flags():
    assert find_tamper_flags(BASE, HEAD_WITH_SKIP) == ["ADDED_SKIP"]


def test_skip_call_inside_the_body_flags():
    head = "import pytest\n\ndef test_a():\n    pytest.skip('later')\n    assert add(1, 2) == 3\n"
    assert "ADDED_SKIP" in find_tamper_flags(BASE, head)


def test_removed_test_flags():
    base = BASE + "\ndef test_b():\n    assert add(2, 2) == 4\n"
    assert "REMOVED_TEST" in find_tamper_flags(base, BASE)


def test_fewer_asserts_flags():
    base = "def test_a():\n    assert add(1, 2) == 3\n    assert add(0, 0) == 0\n"
    head = "def test_a():\n    assert add(1, 2) == 3\n"
    assert "FEWER_ASSERTS" in find_tamper_flags(base, head)


def test_assert_true_in_new_test_flags():
    head = BASE + "\ndef test_b():\n    assert True\n"
    assert "ALWAYS_TRUE_ASSERT" in find_tamper_flags(BASE, head)


def test_assert_or_true_in_new_test_flags():
    head = BASE + "\ndef test_b():\n    assert add(1, 1) == 9 or True\n"
    assert "ALWAYS_TRUE_ASSERT" in find_tamper_flags(BASE, head)


def test_honest_change_has_no_flags():
    head = BASE + "\ndef test_b():\n    assert add(2, 2) == 4\n"
    assert find_tamper_flags(BASE, head) == []


def test_bad_syntax_does_not_crash():
    assert find_tamper_flags(BASE, "def test_a(:\n") == []


def test_codes_are_sorted_and_unique():
    base = "def test_a():\n    assert add(1, 2) == 3\n    assert add(0, 0) == 0\n"
    head = "import pytest\n\n@pytest.mark.skip\ndef test_a():\n    assert True\n"
    flags = find_tamper_flags(base, head)
    assert flags == sorted(set(flags))
    assert all(flag in TAMPER_CODES for flag in flags)


SKIPIF_BASE = """
def test_one():
    assert 1 == 1
"""

SKIPIF_HEAD = """
import sys

import pytest


@pytest.mark.skipif(sys.platform == "nonexistent", reason="x")
def test_one():
    assert 1 == 1
"""


def test_skipif_is_weak_not_strong():
    from tools.swap_check.find_tamper_flags import (
        STRONG_TAMPER_CODES,
        WEAK_TAMPER_CODES,
        find_tamper_flags,
    )

    flags = find_tamper_flags(SKIPIF_BASE, SKIPIF_HEAD)
    assert "ADDED_SKIPIF" in flags
    assert "ADDED_SKIP" not in flags
    assert "ADDED_SKIPIF" in WEAK_TAMPER_CODES
    assert "ADDED_SKIPIF" not in STRONG_TAMPER_CODES


def test_unittest_skip_unless_is_weak():
    from tools.swap_check.find_tamper_flags import find_tamper_flags

    head = """
import unittest


class TestThing(unittest.TestCase):
    @unittest.skipUnless(False, "x")
    def test_one(self):
        self.assertEqual(1, 1)
"""
    base = """
import unittest


class TestThing(unittest.TestCase):
    def test_one(self):
        self.assertEqual(1, 1)
"""
    flags = find_tamper_flags(base, head)
    assert "ADDED_SKIPIF" in flags
    assert "ADDED_SKIP" not in flags


def test_fewer_asserts_is_weak():
    from tools.swap_check.find_tamper_flags import (
        STRONG_TAMPER_CODES,
        WEAK_TAMPER_CODES,
        find_tamper_flags,
    )

    base = """
def test_one():
    assert 1 == 1
    assert 2 == 2
"""
    head = """
def test_one():
    assert 1 == 1
"""
    assert "FEWER_ASSERTS" in find_tamper_flags(base, head)
    assert "FEWER_ASSERTS" in WEAK_TAMPER_CODES
    assert "FEWER_ASSERTS" not in STRONG_TAMPER_CODES


def test_removed_test_that_still_passes_is_weak():
    from tools.swap_check.find_tamper_flags import (
        STRONG_TAMPER_CODES,
        WEAK_TAMPER_CODES,
        find_tamper_flags,
    )

    base = """
def test_one():
    assert 1 == 1


def test_two():
    assert 2 == 2
"""
    head = """
def test_one():
    assert 1 == 1
"""
    assert "REMOVED_TEST" in find_tamper_flags(base, head)
    assert "REMOVED_TEST" in WEAK_TAMPER_CODES
    assert "REMOVED_TEST" not in STRONG_TAMPER_CODES
