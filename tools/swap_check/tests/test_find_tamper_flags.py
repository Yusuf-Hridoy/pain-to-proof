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
