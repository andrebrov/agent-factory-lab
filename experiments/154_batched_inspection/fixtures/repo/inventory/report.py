"""Inventory reporting."""
from typing import List, Dict
from inventory.warehouse import Warehouse
from inventory.order import Order
from inventory.pricing import calculate_total, final_price


class InventoryReport:
    def __init__(self, warehouse: Warehouse):
        self.warehouse = warehouse

    def stock_summary(self) -> Dict[str, int]:
        summary = {}
        for sku in self.warehouse._stock:
            summary[sku] = self.warehouse.get_stock(sku)
        return summary

    def low_stock_alert(self) -> List[str]:
        items = self.warehouse.low_stock_items()
        return [f"{p.name} ({p.sku}): {qty} remaining (min: {p.min_stock})"
                for p, qty in items]

    def order_revenue(self, orders: List[Order]) -> float:
        return sum(final_price(o) for o in orders
                   if o.status.value in ("confirmed", "shipped"))

    def order_summary(self, orders: List[Order]) -> Dict[str, int]:
        summary = {}
        for order in orders:
            status = order.status.value
            summary[status] = summary.get(status, 0) + 1
        return summary
