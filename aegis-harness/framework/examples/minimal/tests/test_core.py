from minapp.core import greet


def test_greet():
    assert greet("aegis") == "hello, aegis"
