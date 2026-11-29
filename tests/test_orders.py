from decimal import Decimal

import pytest

from shop.cart import Cart, Item
from shop.inventory import OutOfStock
from shop.orders import (
    InvalidTransition,
    OrderStatus,
    cancel_order,
    place_order,
    ship_order,
)

from .conftest import DAY


def test_new_order_has_status_new_and_totals(order):
    assert order.status is OrderStatus.NEW
    assert order.goods_total == Decimal("348.00")
    assert order.delivery == Decimal("200.00")
    assert order.total == Decimal("548.00")


def test_place_order_reserves_stock(order, inventory):
    assert inventory.available("book") == 8
    assert inventory.available("pen") == 97


def test_place_order_rejects_empty_cart(inventory):
    with pytest.raises(ValueError, match="пуста"):
        place_order(2, Cart(), "city", inventory, DAY)


def test_place_order_rolls_back_reserve_when_stock_is_short(inventory):
    cart = Cart()
    cart.add(Item("book", "Книга", Decimal("100.00"), quantity=2))
    cart.add(Item("mug", "Кружка", Decimal("250.00"), quantity=5))
    with pytest.raises(OutOfStock):
        place_order(3, cart, "city", inventory, DAY)
    assert inventory.available("book") == 10, "резерв книг должен откатиться"


def test_big_order_gets_free_delivery(inventory):
    cart = Cart()
    cart.add(Item("book", "Книга", Decimal("900.00"), quantity=6))
    order = place_order(4, cart, "region", inventory, DAY)
    assert order.delivery == Decimal("0.00")


def test_full_happy_path_statuses(order, inventory):
    for status in (OrderStatus.PAID, OrderStatus.SHIPPED, OrderStatus.DELIVERED):
        order.transition(status)
    assert order.history == [
        OrderStatus.NEW,
        OrderStatus.PAID,
        OrderStatus.SHIPPED,
        OrderStatus.DELIVERED,
    ]


@pytest.mark.parametrize(
    ("start", "target"),
    [
        (OrderStatus.NEW, OrderStatus.SHIPPED),
        (OrderStatus.NEW, OrderStatus.DELIVERED),
        (OrderStatus.PAID, OrderStatus.DELIVERED),
        (OrderStatus.SHIPPED, OrderStatus.CANCELLED),
        (OrderStatus.DELIVERED, OrderStatus.CANCELLED),
        (OrderStatus.CANCELLED, OrderStatus.PAID),
    ],
)
def test_forbidden_transitions(order, start, target):
    order.status = start
    with pytest.raises(InvalidTransition):
        order.transition(target)


def test_cancel_new_order_releases_stock(order, inventory):
    cancel_order(order, inventory)
    assert order.status is OrderStatus.CANCELLED
    assert inventory.available("book") == 10


def test_ship_order_writes_stock_off(order, inventory):
    order.transition(OrderStatus.PAID)
    ship_order(order, inventory)
    assert inventory.stock["book"] == 8
    assert inventory.available("book") == 8


def test_cannot_ship_unpaid_order(order, inventory):
    with pytest.raises(InvalidTransition, match="new -> shipped"):
        ship_order(order, inventory)
