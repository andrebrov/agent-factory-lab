"""Shipping cost calculations."""
from inventory.order import Order


RATES = {
    "standard": 0.50,
    "express": 1.20,
    "overnight": 2.50,
}

FREE_SHIPPING_THRESHOLD = 100.0


def shipping_cost(order: Order, method: str = "standard") -> float:
    rate = RATES.get(method, RATES["standard"])
    cost = order.total_weight * rate
    if order.subtotal >= FREE_SHIPPING_THRESHOLD and method == "standard":
        return 0.0
    return round(cost, 2)
