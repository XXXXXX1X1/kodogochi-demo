from datetime import timedelta
from decimal import Decimal

import pytest

from shop.orders import OrderStatus
from shop.payments import RefundError, card_fee, pay, refund

from .conftest import DAY


@pytest.fixture
def payment(order):
    return pay(order, DAY)


def test_fee_is_two_and_a_half_percent():
    assert card_fee(Decimal("1000.00")) == Decimal("25.00")


def test_fee_has_a_minimum():
    assert card_fee(Decimal("100.00")) == Decimal("10.00")


def test_fee_rounds_to_kopecks():
    assert card_fee(Decimal("1234.56")) == Decimal("30.86")


def test_pay_moves_order_to_paid_and_takes_its_total(order, payment):
    assert order.status is OrderStatus.PAID
    assert payment.amount == order.total == Decimal("548.00")
    assert payment.fee == Decimal("13.70")


def test_partial_refund_leaves_the_rest(payment):
    left = refund(payment, Decimal("100.00"), DAY + timedelta(days=1))
    assert left == Decimal("448.00")


def test_refund_on_the_last_day_is_allowed(payment):
    refund(payment, Decimal("10.00"), DAY + timedelta(days=14))
    assert payment.refunded == Decimal("10.00")


def test_refund_after_the_window_is_rejected(payment):
    with pytest.raises(RefundError, match="Срок возврата"):
        refund(payment, Decimal("10.00"), DAY + timedelta(days=15))


def test_refund_cannot_exceed_paid_amount(payment):
    refund(payment, Decimal("500.00"), DAY)
    with pytest.raises(RefundError, match="не больше 48.00"):
        refund(payment, Decimal("50.00"), DAY)


def test_refund_must_be_positive(payment):
    with pytest.raises(RefundError):
        refund(payment, Decimal("0"), DAY)
