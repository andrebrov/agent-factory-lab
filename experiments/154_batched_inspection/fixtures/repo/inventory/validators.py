"""Input validators for the inventory system."""


def validate_sku(sku: str) -> bool:
    if not sku or not isinstance(sku, str):
        return False
    return len(sku) >= 3 and sku.isalnum()


def validate_quantity(qty: int) -> bool:
    return isinstance(qty, int) and qty >= 0


def validate_price(price: float) -> bool:
    return isinstance(price, (int, float)) and price >= 0


def validate_discount(pct: float) -> bool:
    return isinstance(pct, (int, float)) and 0 <= pct <= 100
