from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from shop.pricing import (
    add_vat,
    apply_discount,
    promo_percent,
    round_money,
    vat_part,
)


def test_round_money_rounds_half_up():
    assert round_money(Decimal("10.005")) == Decimal("10.01")


def test_round_money_keeps_two_places():
    assert round_money(Decimal("7")) == Decimal("7.00")


def test_apply_discount_percent():
    assert apply_discount(Decimal("200.00"), Decimal("15")) == Decimal("170.00")


def test_apply_discount_zero_keeps_price():
    assert apply_discount(Decimal("99.90"), Decimal("0")) == Decimal("99.90")


@pytest.mark.parametrize("percent", [Decimal("-1"), Decimal("100.5")])
def test_apply_discount_rejects_bad_percent(percent):
    with pytest.raises(ValueError):
        apply_discount(Decimal("100"), percent)


def test_promo_code_ignores_case_and_spaces():
    assert promo_percent("  welcome10 ") == Decimal("10")


def test_unknown_promo_code_raises():
    with pytest.raises(ValueError, match="Неизвестный промокод"):
        promo_percent("FREEMONEY")


def test_add_vat():
    assert add_vat(Decimal("100.00")) == Decimal("120.00")


def test_vat_part_of_gross():
    assert vat_part(Decimal("120.00")) == Decimal("20.00")


@settings(max_examples=50, deadline=None)
@given(
    price=st.decimals(min_value=0, max_value=100000, places=2),
    percent=st.integers(min_value=0, max_value=100),
)
def test_discount_never_raises_price(price, percent):
    result = apply_discount(price, Decimal(percent))
    assert Decimal("0") <= result <= price
