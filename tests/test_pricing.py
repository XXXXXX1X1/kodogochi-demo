from decimal import Decimal

import pytest

from shop.pricing import (
    add_vat,
    apply_discount,
    bulk_percent,
    discount_amount,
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


def test_discount_amount_is_a_share_of_the_price():
    assert discount_amount(Decimal("250"), Decimal("20")) == Decimal("50")


@pytest.mark.parametrize("percent", [Decimal("-1"), Decimal("100.5")])
def test_apply_discount_rejects_bad_percent(percent):
    with pytest.raises(ValueError):
        apply_discount(Decimal("100"), percent)


def test_promo_code_ignores_case_and_spaces():
    assert promo_percent("  welcome10 ") == Decimal("10")


def test_unknown_promo_code_raises():
    with pytest.raises(ValueError, match="Неизвестный промокод"):
        promo_percent("FREEMONEY")


@pytest.mark.parametrize(
    ("quantity", "expected"),
    [(1, "0"), (9, "0"), (10, "5"), (49, "5"), (50, "10"), (500, "10")],
)
def test_bulk_percent_steps(quantity, expected):
    assert bulk_percent(quantity) == Decimal(expected), f"для {quantity} шт."


def test_add_vat():
    assert add_vat(Decimal("100.00")) == Decimal("120.00")


def test_add_vat_rounds_to_kopecks():
    assert add_vat(Decimal("33.33")) == Decimal("40.00")


def test_vat_part_of_gross():
    assert vat_part(Decimal("120.00")) == Decimal("20.00")
