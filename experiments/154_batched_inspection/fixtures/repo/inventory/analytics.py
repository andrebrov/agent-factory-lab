"""Analytics helpers for order data."""
from typing import List, Dict
from collections import Counter
from inventory.order import Order
from inventory.product import Category


def orders_by_category(orders: List[Order]) -> Dict[str, int]:
    counter = Counter()
    for order in orders:
        for line in order.lines:
            counter[line.product.category.value] += line.quantity
    return dict(counter)


def average_order_value(orders: List[Order]) -> float:
    if not orders:
        return 0.0
    return sum(o.subtotal for o in orders) / len(orders)


def top_products(orders: List[Order], n: int = 5) -> List[tuple]:
    counter = Counter()
    for order in orders:
        for line in order.lines:
            counter[line.product.sku] += line.quantity
    return counter.most_common(n)
