"""Pricing and discount calculations.

BUG: apply_discount uses integer division instead of float division,
causing incorrect discount amounts for non-round percentages.
This is the cross-module bug that agents must find and fix.
"""
from inventory.order import Order

TAX_RATE = 0.08


def calculate_total(order: Order) -> float:
    """Calculate order total with tax applied to taxable items."""
    taxable = sum(
        line.line_total for line in order.lines if line.product.taxable
    )
    non_taxable = sum(
        line.line_total for line in order.lines if not line.product.taxable
    )
    return taxable * (1 + TAX_RATE) + non_taxable


def apply_discount(order: Order) -> float:
    """Apply percentage discount to order subtotal.

    BUG: Uses integer division (//) instead of float division (/).
    Example: 15% of $99.99 → should be $14.9985, but // gives $14.0
    """
    subtotal = order.subtotal
    discount_amount = subtotal * order.discount_pct // 100  # BUG: should be / 100
    return subtotal - discount_amount


def final_price(order: Order) -> float:
    """Calculate final price: apply discount first, then tax."""
    discounted = apply_discount(order)
    taxable_ratio = sum(
        line.line_total for line in order.lines if line.product.taxable
    ) / max(order.subtotal, 0.01)
    tax = discounted * taxable_ratio * TAX_RATE
    return discounted + tax
