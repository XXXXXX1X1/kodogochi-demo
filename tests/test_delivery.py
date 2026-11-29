from decimal import Decimal

import pytest

from shop.delivery import delivery_cost


def test_city_within_included_weight():
    assert delivery_cost(Decimal("1.5"), "city") == Decimal("200.00")


def test_region_base_rate():
    assert delivery_cost(Decimal("2"), "region") == Decimal("450.00")


def test_extra_weight_counts_started_kilograms():
    assert delivery_cost(Decimal("3.2"), "city") == Decimal("300.00")


def test_free_delivery_from_threshold():
    assert delivery_cost(Decimal("10"), "country", Decimal("5000")) == Decimal("0.00")


def test_zero_weight_rejected():
    with pytest.raises(ValueError):
        delivery_cost(Decimal("0"), "city")


def test_unknown_zone_raises_key_error():
    with pytest.raises(KeyError):
        delivery_cost(Decimal("1"), "moon")
