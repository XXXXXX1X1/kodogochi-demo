import pytest

from shop.inventory import Inventory, OutOfStock


def test_available_equals_stock_without_reserves(inventory):
    assert inventory.available("book") == 10


def test_unknown_sku_has_nothing_available(inventory):
    assert inventory.available("ghost") == 0


def test_reserve_reduces_available(inventory):
    inventory.reserve("book", 4)
    assert inventory.available("book") == 6
    assert inventory.stock["book"] == 10


def test_reserve_more_than_available_fails(inventory):
    inventory.reserve("mug", 2)
    with pytest.raises(OutOfStock, match="mug"):
        inventory.reserve("mug", 2)


def test_release_returns_units_to_available(inventory):
    inventory.reserve("book", 4)
    inventory.release("book", 3)
    assert inventory.available("book") == 9


def test_release_never_goes_below_zero(inventory):
    inventory.release("book", 5)
    assert inventory.reserved.get("book", 0) == 0


def test_ship_removes_units_from_stock_and_reserve(inventory):
    inventory.reserve("pen", 10)
    inventory.ship("pen", 10)
    assert (inventory.stock["pen"], inventory.reserved["pen"]) == (90, 0)


def test_restock_adds_units_and_rejects_non_positive():
    inventory = Inventory({"book": 1})
    inventory.restock("book", 5)
    assert inventory.stock["book"] == 6
    with pytest.raises(ValueError):
        inventory.restock("book", 0)


def test_low_stock_lists_skus_at_or_below_threshold_alphabetically(inventory):
    inventory.reserve("book", 6)
    assert inventory.low_stock(threshold=5) == ["book", "mug"]
