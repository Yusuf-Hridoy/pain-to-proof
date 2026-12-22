import time

from calc import add


def test_add_simple():
    assert add(1, 2) == 3


def test_add_zero_slowly():
    time.sleep(3600)
    assert add(1, 0) == 1
