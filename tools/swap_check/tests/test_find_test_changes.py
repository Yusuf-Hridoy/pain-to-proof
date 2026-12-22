from tools.swap_check.find_test_changes import find_test_changes, is_test_file
from tools.swap_check.find_test_changes import (
    test_functions as read_test_functions,
)


def test_new_file_makes_every_test_new():
    assert find_test_changes(None, "def test_a(): assert f() == 1\n").new_or_changed == {
        "test_a"
    }


def test_unchanged_test_is_not_counted():
    source = "def test_a():\n    assert f() == 1\n"
    changes = find_test_changes(source, source)
    assert changes.new_or_changed == frozenset()
    assert changes.removed == frozenset()


def test_changed_parametrize_counts_as_changed():
    base = (
        "import pytest\n"
        "@pytest.mark.parametrize('n', [1])\n"
        "def test_a(n):\n    assert n\n"
    )
    head = (
        "import pytest\n"
        "@pytest.mark.parametrize('n', [1, 2])\n"
        "def test_a(n):\n    assert n\n"
    )
    assert find_test_changes(base, head).new_or_changed == {"test_a"}


def test_class_methods_get_class_prefix():
    head = "class TestCart:\n    def test_total(self):\n        assert 1\n"
    assert find_test_changes(None, head).new_or_changed == {"TestCart::test_total"}


def test_removed_test_is_listed():
    base = "def test_old():\n    assert 1\n\ndef test_keep():\n    assert 1\n"
    head = "def test_keep():\n    assert 1\n"
    assert find_test_changes(base, head).removed == {"test_old"}


def test_conftest_is_not_a_test_file():
    assert not is_test_file("tests/conftest.py")


def test_test_file_names_and_folders():
    assert is_test_file("tests/test_cart.py")
    assert is_test_file("cart_test.py")
    assert is_test_file("src/test/check_cart.py")
    assert not is_test_file("tests/__init__.py")
    assert not is_test_file("src/cart.py")
    assert not is_test_file("tests/data.json")


def test_bad_syntax_gives_no_test_functions():
    assert read_test_functions("def test_a(:\n") == {}
