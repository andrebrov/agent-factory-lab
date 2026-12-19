"""Hidden regression tests — 16 tests. Not shown to agents during runs."""
import pytest
from inventory.product import Product, Category
from inventory.warehouse import Warehouse
from inventory.order import Order, OrderLine, OrderStatus
from inventory.pricing import apply_discount, calculate_total, final_price
from inventory.report import InventoryReport
from inventory.shipping import shipping_cost
from inventory.analytics import orders_by_category, average_order_value, top_products
from inventory.bulk_ops import bulk_restock


@pytest.fixture
def sample_products():
    return [
        Product(sku="ELEC1", name="Laptop", price=999.99, category=Category.ELECTRONICS, weight_kg=2.5),
        Product(sku="CLTH1", name="Shirt", price=29.99, category=Category.CLOTHING, weight_kg=0.3),
        Product(sku="FOOD1", name="Granola", price=5.99, category=Category.FOOD, weight_kg=0.5, taxable=False),
        Product(sku="BOOK1", name="Novel", price=14.99, category=Category.BOOKS, weight_kg=0.4, taxable=False),
    ]


@pytest.fixture
def stocked_warehouse(sample_products):
    w = Warehouse("Test")
    for p in sample_products:
        w.add_product(p, 100)
    return w


# --- Pricing bug tests (the core cross-module bug) ---

def test_discount_float_division(sample_products):
    """The main bug: apply_discount uses // instead of /."""
    o = Order(order_id="T1", discount_pct=15.0)
    o.add_line(sample_products[0], 1)  # $999.99
    result = apply_discount(o)
    expected = 999.99 * (1 - 15.0 / 100)  # $849.9915
    assert abs(result - expected) < 0.01, f"Expected ~{expected}, got {result}"


def test_discount_7_5_pct(sample_products):
    """Non-round discount percentage exercises float division."""
    o = Order(order_id="T2", discount_pct=7.5)
    o.add_line(sample_products[1], 2)  # $59.98
    result = apply_discount(o)
    expected = 59.98 * (1 - 7.5 / 100)  # $55.4815
    assert abs(result - expected) < 0.01


def test_discount_zero(sample_products):
    o = Order(order_id="T3", discount_pct=0.0)
    o.add_line(sample_products[0], 1)
    assert apply_discount(o) == 999.99


def test_final_price_with_discount(sample_products):
    """final_price depends on apply_discount — cascading bug."""
    o = Order(order_id="T4", discount_pct=10.0)
    o.add_line(sample_products[0], 1)
    result = final_price(o)
    discounted = 999.99 * 0.9  # $899.991
    expected = discounted + discounted * 0.08  # all taxable
    assert abs(result - expected) < 0.1


# --- Warehouse tests ---

def test_reserve_insufficient(stocked_warehouse):
    assert stocked_warehouse.reserve("ELEC1", 101) is False
    assert stocked_warehouse.get_stock("ELEC1") == 100


def test_reserve_exact(stocked_warehouse):
    assert stocked_warehouse.reserve("ELEC1", 100) is True
    assert stocked_warehouse.get_stock("ELEC1") == 0


def test_low_stock_detection(sample_products):
    w = Warehouse("Low")
    w.add_product(sample_products[0], 5)  # min_stock=10
    w.add_product(sample_products[1], 50)
    low = w.low_stock_items()
    assert len(low) == 1
    assert low[0][0].sku == "ELEC1"


# --- Order tests ---

def test_order_confirm_reserves_stock(stocked_warehouse, sample_products):
    o = Order(order_id="C1")
    o.add_line(sample_products[0], 10)
    assert o.confirm(stocked_warehouse) is True
    assert o.status == OrderStatus.CONFIRMED
    assert stocked_warehouse.get_stock("ELEC1") == 90


def test_order_add_duplicate_sku(sample_products):
    o = Order(order_id="DUP1")
    o.add_line(sample_products[0], 2)
    o.add_line(sample_products[0], 3)
    assert len(o.lines) == 1
    assert o.lines[0].quantity == 5


# --- Report tests ---

def test_order_revenue_uses_final_price(stocked_warehouse, sample_products):
    o = Order(order_id="R1", discount_pct=10.0)
    o.add_line(sample_products[0], 1)
    o.status = OrderStatus.CONFIRMED
    report = InventoryReport(stocked_warehouse)
    rev = report.order_revenue([o])
    discounted = 999.99 * 0.9
    expected = discounted + discounted * 0.08
    assert abs(rev - expected) < 0.1


def test_stock_summary(stocked_warehouse):
    summary = InventoryReport(stocked_warehouse).stock_summary()
    assert summary["ELEC1"] == 100
    assert len(summary) == 4


# --- Shipping tests ---

def test_free_shipping_standard(sample_products):
    o = Order(order_id="S1")
    o.add_line(sample_products[0], 1)  # $999.99 > $100 threshold
    assert shipping_cost(o, "standard") == 0.0


def test_express_shipping_no_free(sample_products):
    o = Order(order_id="S2")
    o.add_line(sample_products[0], 1)
    cost = shipping_cost(o, "express")
    assert cost == round(2.5 * 1.20, 2)


# --- Analytics tests ---

def test_average_order_value(sample_products):
    o1 = Order(order_id="A1")
    o1.add_line(sample_products[0], 1)
    o2 = Order(order_id="A2")
    o2.add_line(sample_products[1], 2)
    avg = average_order_value([o1, o2])
    expected = (999.99 + 59.98) / 2
    assert abs(avg - expected) < 0.01


# --- Bulk ops tests ---

def test_bulk_restock_mixed(stocked_warehouse):
    result = bulk_restock(stocked_warehouse, [("ELEC1", 10), ("FAKE", 5)])
    assert result["success"] == 1
    assert result["failed"] == 1
    assert stocked_warehouse.get_stock("ELEC1") == 110
