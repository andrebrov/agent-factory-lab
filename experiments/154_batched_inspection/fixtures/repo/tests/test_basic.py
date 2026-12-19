"""Basic tests that ship with the fixture (agent sees these). Some fail due to the bug."""
import pytest
from inventory.product import Product, Category
from inventory.warehouse import Warehouse
from inventory.order import Order, OrderLine
from inventory.pricing import apply_discount, calculate_total


def test_product_creation():
    p = Product(sku="ABC123", name="Widget", price=9.99, category=Category.ELECTRONICS)
    assert p.sku == "ABC123"
    assert p.price == 9.99


def test_warehouse_add_and_get():
    w = Warehouse("Main")
    p = Product(sku="SKU1", name="Item", price=10.0, category=Category.BOOKS)
    w.add_product(p, 50)
    assert w.get_stock("SKU1") == 50


def test_order_subtotal():
    p = Product(sku="A1", name="Thing", price=25.0, category=Category.CLOTHING)
    o = Order(order_id="O1")
    o.add_line(p, 3)
    assert o.subtotal == 75.0


def test_discount_15pct():
    """This test exposes the integer division bug in pricing.py."""
    p = Product(sku="X1", name="Gadget", price=99.99, category=Category.ELECTRONICS)
    o = Order(order_id="D1", discount_pct=15.0)
    o.add_line(p, 1)
    discounted = apply_discount(o)
    expected = 99.99 - (99.99 * 15.0 / 100)  # 84.9915
    assert abs(discounted - expected) < 0.01, f"Expected ~{expected}, got {discounted}"
