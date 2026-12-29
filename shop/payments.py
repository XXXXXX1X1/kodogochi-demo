"""Оплата: комиссия эквайринга и возвраты с ограничениями."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from shop.orders import Order, OrderStatus
from shop.pricing import round_money

FEE_PERCENT = Decimal("2.5")
FEE_MIN = Decimal("10.00")
REFUND_WINDOW_DAYS = 14


class RefundError(Exception):
    """Возврат не разрешён правилами магазина."""


@dataclass
class Payment:
    order_id: int
    amount: Decimal
    fee: Decimal
    paid_on: date
    refunded: Decimal = Decimal("0.00")

    @property
    def refundable(self) -> Decimal:
        return self.amount - self.refunded


def card_fee(amount: Decimal) -> Decimal:
    """Комиссия 2,5% от суммы, но не меньше 10 рублей."""
    return max(round_money(amount * FEE_PERCENT / Decimal("100")), FEE_MIN)


def pay(order: Order, paid_on: date) -> Payment:
    order.transition(OrderStatus.PAID)
    return Payment(order.id, order.total, card_fee(order.total), paid_on)


def refund(payment: Payment, amount: Decimal, on: date) -> Decimal:
    """Возврат не позже 14 дней после оплаты и не больше заплаченного; результат - остаток."""
    if amount <= 0:
        raise RefundError("Сумма возврата должна быть больше нуля")
    if (on - payment.paid_on).days > REFUND_WINDOW_DAYS:
        raise RefundError(f"Срок возврата ({REFUND_WINDOW_DAYS} дней) истёк")
    if amount > payment.refundable:
        raise RefundError(f"Можно вернуть не больше {payment.refundable}")
    previous = payment.refunded
    payment.refunded += amount
    return payment.refundable
