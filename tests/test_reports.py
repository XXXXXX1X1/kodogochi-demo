from datetime import date, timedelta
from decimal import Decimal

import pytest

from shop.cart import Cart, Item
from shop.orders import OrderStatus, place_order
from shop.reports import cancel_rate, daily_revenue, revenue_by_day, top_products

from .conftest import DAY


@pytest.fixture
def orders(inventory):
    def make(order_id: int, sku: str, qty: int, day: date, status: OrderStatus):
        cart = Cart()
        cart.add(Item(sku, sku, Decimal("100.00"), quantity=qty))
        order = place_order(order_id, cart, "city", inventory, day)
        order.status = status
        return order

    return [
        make(1, "book", 2, DAY, OrderStatus.PAID),
        make(2, "pen", 5, DAY, OrderStatus.DELIVERED),
        make(3, "book", 1, DAY, OrderStatus.CANCELLED),
        make(4, "pen", 1, DAY + timedelta(days=1), OrderStatus.NEW),
        make(5, "mug", 2, DAY + timedelta(days=1), OrderStatus.SHIPPED),
    ]


def test_daily_revenue_counts_only_paid_orders(orders):
    assert daily_revenue(orders, DAY) == Decimal("1290.00")


def test_daily_revenue_of_a_day_without_orders_is_zero(orders):
    assert daily_revenue(orders, DAY + timedelta(days=9)) == Decimal("0.00")


def test_revenue_by_day_lists_every_day_in_order(orders):
    assert list(revenue_by_day(orders)) == [DAY, DAY + timedelta(days=1)]
    assert revenue_by_day(orders)[DAY + timedelta(days=1)] == Decimal("440.00")


def test_top_products_sorted_by_quantity(orders):
    assert top_products(orders) == [("pen", 6), ("book", 2), ("mug", 2)]


def test_top_products_limit(orders):
    assert top_products(orders, limit=1) == [("pen", 6)]


def test_top_products_ignores_cancelled_orders(orders):
    assert ("book", 3) not in top_products(orders)


def test_cancel_rate_is_a_percentage(orders):
    assert cancel_rate(orders) == Decimal("20.00")


def test_cancel_rate_without_orders():
    assert cancel_rate([]) == Decimal("0.00")
