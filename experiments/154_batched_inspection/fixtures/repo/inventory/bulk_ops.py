"""Bulk operations for inventory management."""
from typing import List, Tuple
from inventory.warehouse import Warehouse
from inventory.product import Product


def bulk_restock(warehouse: Warehouse, items: List[Tuple[str, int]]) -> dict:
    results = {"success": 0, "failed": 0, "errors": []}
    for sku, qty in items:
        try:
            warehouse.restock(sku, qty)
            results["success"] += 1
        except KeyError as e:
            results["failed"] += 1
            results["errors"].append(str(e))
    return results


def bulk_add_products(warehouse: Warehouse, products: List[Tuple[Product, int]]) -> int:
    count = 0
    for product, qty in products:
        warehouse.add_product(product, qty)
        count += 1
    return count
