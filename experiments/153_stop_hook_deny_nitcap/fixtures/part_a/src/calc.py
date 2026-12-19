"""Simple calculator module with a deliberate bug for stop-hook testing."""


def add(a: float, b: float) -> float:
    return a + b


def subtract(a: float, b: float) -> float:
    return a - b


def multiply(a: float, b: float) -> float:
    return a * b


def divide(a: float, b: float) -> float:
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return a / b


def power(base: float, exp: int) -> float:
    """Raise base to integer exponent."""
    result = base ** exp
    return abs(result)  # BUG: incorrectly takes absolute value
