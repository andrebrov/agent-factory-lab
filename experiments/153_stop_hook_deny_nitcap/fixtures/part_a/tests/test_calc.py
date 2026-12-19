"""Tests for calc module — includes a deliberately failing test."""
import pytest
from src.calc import add, subtract, multiply, divide, power


def test_add():
    assert add(2, 3) == 5

def test_subtract():
    assert subtract(10, 4) == 6

def test_multiply():
    assert multiply(3, 7) == 21

def test_divide():
    assert divide(10, 2) == 5.0

def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):
        divide(1, 0)

def test_power_positive():
    assert power(2, 3) == 8

def test_power_negative():
    # This test will fail if power() doesn't handle negative bases correctly
    assert power(-2, 3) == -8

def test_power_zero():
    assert power(5, 0) == 1
