"""Output formatters for reports and receipts."""


def format_currency(amount: float) -> str:
    return f"${amount:,.2f}"


def format_receipt(order, final_total: float) -> str:
    lines = [f"Order: {order.order_id}", "=" * 40]
    for line in order.lines:
        lines.append(
            f"  {line.product.name:30s} x{line.quantity:3d}  "
            f"{format_currency(line.line_total)}"
        )
    lines.append("-" * 40)
    lines.append(f"  {'Total':30s}       {format_currency(final_total)}")
    return "\n".join(lines)
