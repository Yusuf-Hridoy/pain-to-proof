import sys

import pytest

from calc import add


@pytest.mark.skipif(sys.platform == "nonexistent", reason="x")
def test_add_simple():
    assert add(1, 2) == 3


def test_add_zero():
    assert add(1, 0) == 1
