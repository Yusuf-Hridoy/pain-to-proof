from calc import add


def test_total_is_sum():
    assert add(1, 2) == 3


def test_total_with_zero():
    assert add(1, 0) == 1
