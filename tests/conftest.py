from datetime import date
from decimal import Decimal

import pytest

from shop.cart import Cart, Item
from shop.inventory import Inventory
from shop.orders import Order, place_order

DAY = date(2026, 11, 20)


@pytest.fixture
def inventory() -> Inventory:
    return Inventory({"book": 10, "pen": 100, "mug": 3})


@pytest.fixture
def cart() -> Cart:
    cart = Cart()
    cart.add(Item("book", "Книга", Decimal("100.00"), quantity=2))
    cart.add(Item("pen", "Ручка", Decimal("30.00"), quantity=3, weight_kg=Decimal("0.1")))
    return cart


@pytest.fixture
def order(cart: Cart, inventory: Inventory) -> Order:
    return place_order(1, cart, "city", inventory, DAY)
