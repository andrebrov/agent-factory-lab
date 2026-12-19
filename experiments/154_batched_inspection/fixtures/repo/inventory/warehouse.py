"""Warehouse stock management."""
from typing import Dict
from inventory.product import Product


class Warehouse:
    def __init__(self, name: str):
        self.name = name
        self._stock: Dict[str, int] = {}
        self._products: Dict[str, Product] = {}

    def add_product(self, product: Product, quantity: int = 0) -> None:
        self._products[product.sku] = product
        self._stock[product.sku] = self._stock.get(product.sku, 0) + quantity

    def restock(self, sku: str, quantity: int) -> int:
        if sku not in self._products:
            raise KeyError(f"Unknown SKU: {sku}")
        self._stock[sku] = self._stock.get(sku, 0) + quantity
        return self._stock[sku]

    def reserve(self, sku: str, quantity: int) -> bool:
        available = self._stock.get(sku, 0)
        if available >= quantity:
            self._stock[sku] = available - quantity
            return True
        return False

    def get_stock(self, sku: str) -> int:
        return self._stock.get(sku, 0)

    def get_product(self, sku: str) -> Product:
        if sku not in self._products:
            raise KeyError(f"Unknown SKU: {sku}")
        return self._products[sku]

    def low_stock_items(self) -> list:
        result = []
        for sku, qty in self._stock.items():
            product = self._products[sku]
            if qty < product.min_stock:
                result.append((product, qty))
        return result
