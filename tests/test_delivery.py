from decimal import Decimal

import pytest

from shop.delivery import delivery_cost, delivery_days


def test_city_within_included_weight():
    assert delivery_cost(Decimal("1.5"), "city") == Decimal("200.00")


def test_region_base_rate():
    assert delivery_cost(Decimal("2"), "region") == Decimal("450.00")


def test_extra_weight_counts_started_kilograms():
    assert delivery_cost(Decimal("3.2"), "city") == Decimal("300.00")


def test_free_delivery_from_threshold():
    assert delivery_cost(Decimal("10"), "country", Decimal("5000")) == Decimal("0.00")


def test_delivery_is_paid_just_below_the_free_threshold():
    assert delivery_cost(Decimal("1"), "city", Decimal("4999.99")) == Decimal("200.00")


def test_zero_weight_rejected():
    with pytest.raises(ValueError):
        delivery_cost(Decimal("0"), "city")


def test_unknown_zone_raises_key_error():
    with pytest.raises(KeyError):
        delivery_cost(Decimal("1"), "moon")


@pytest.mark.parametrize(("zone", "days"), [("city", 1), ("region", 3), ("country", 7)])
def test_delivery_days_by_zone(zone, days):
    assert delivery_days(zone) == days


def test_express_halves_the_time_but_not_below_one_day():
    assert delivery_days("country", express=True) == 4
    assert delivery_days("city", express=True) == 1
