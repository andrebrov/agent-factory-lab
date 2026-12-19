"""Product model."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Category(Enum):
    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    FOOD = "food"
    BOOKS = "books"


@dataclass
class Product:
    sku: str
    name: str
    price: float
    category: Category
    weight_kg: float = 0.0
    taxable: bool = True
    min_stock: int = 10

    def __post_init__(self):
        if self.price < 0:
            raise ValueError(f"Price must be non-negative, got {self.price}")
        if not self.sku:
            raise ValueError("SKU must be non-empty")
