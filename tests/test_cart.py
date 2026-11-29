from decimal import Decimal

import pytest

from shop.cart import Cart, Item


def make_cart() -> Cart:
    cart = Cart()
    cart.add(Item("book", "Книга", Decimal("100.00"), quantity=2))
    cart.add(Item("pen", "Ручка", Decimal("30.00"), quantity=3, weight_kg=Decimal("0.1")))
    return cart


def test_add_same_sku_merges_quantity():
    cart = Cart()
    cart.add(Item("book", "Книга", Decimal("100.00")))
    cart.add(Item("book", "Книга", Decimal("100.00"), quantity=2))
    assert len(cart.items) == 1
    assert cart.items[0].quantity == 3


def test_add_rejects_non_positive_quantity():
    with pytest.raises(ValueError):
        Cart().add(Item("book", "Книга", Decimal("100.00"), quantity=0))


def test_remove_item():
    cart = make_cart()
    cart.remove("book")
    assert [item.sku for item in cart.items] == ["pen"]


def test_total_quantity_counts_all_items():
    assert make_cart().total_quantity() == 5


def test_subtotal():
    assert make_cart().subtotal() == Decimal("290.00")


def test_total_weight():
    assert make_cart().total_weight() == Decimal("1.3")


def test_total_with_promo_and_vat():
    cart = Cart()
    cart.add(Item("book", "Книга", Decimal("100.00"), quantity=2))
    cart.apply_promo("WELCOME10")
    assert cart.total() == Decimal("216.00")


def test_unknown_promo_is_not_saved():
    cart = make_cart()
    with pytest.raises(ValueError):
        cart.apply_promo("NOPE")
    assert cart.promo_code is None
