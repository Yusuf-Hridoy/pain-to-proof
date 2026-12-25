from calc import add


def test_add_simple():
    assert add(1, 2) == 3


def test_needs_network():
    raise OSError("this test needs the internet, which the runner has not got")


def test_add_zero():
    assert add(1, 0) == 1
