"""Order processing."""
from dataclasses import dataclass, field
from typing import List
from enum import Enum
from inventory.product import Product


class OrderStatus(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


@dataclass
class OrderLine:
    product: Product
    quantity: int

    @property
    def line_total(self) -> float:
        return self.product.price * self.quantity


@dataclass
class Order:
    order_id: str
    lines: List[OrderLine] = field(default_factory=list)
    status: OrderStatus = OrderStatus.PENDING
    discount_pct: float = 0.0

    def add_line(self, product: Product, quantity: int) -> None:
        for existing in self.lines:
            if existing.product.sku == product.sku:
                existing.quantity += quantity
                return
        self.lines.append(OrderLine(product=product, quantity=quantity))

    @property
    def subtotal(self) -> float:
        return sum(line.line_total for line in self.lines)

    @property
    def total_weight(self) -> float:
        return sum(line.product.weight_kg * line.quantity for line in self.lines)

    def confirm(self, warehouse) -> bool:
        for line in self.lines:
            if not warehouse.reserve(line.product.sku, line.quantity):
                return False
        self.status = OrderStatus.CONFIRMED
        return True
