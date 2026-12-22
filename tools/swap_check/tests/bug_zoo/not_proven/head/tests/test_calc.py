from calc import add


def test_add_simple():
    assert add(1, 2) == 3


def test_add_zero_returns_a_number():
    assert isinstance(add(1, 0), int)
