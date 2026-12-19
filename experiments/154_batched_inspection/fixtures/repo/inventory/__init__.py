"""Inventory management system."""
from inventory.product import Product
from inventory.warehouse import Warehouse
from inventory.order import Order, OrderLine
from inventory.pricing import calculate_total, apply_discount
from inventory.report import InventoryReport
