from calc import add


def test_add_zero():
    assert add(2, 0) == 2


def test_add_two():
    assert add(1, 2) == 3
