import pytest

from calc import add


def test_add_simple():
    assert add(1, 2) == 3


@pytest.mark.skip(reason="look at this later")
def test_add_zero():
    assert add(1, 0) == 1
