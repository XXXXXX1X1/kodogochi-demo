import os
from decimal import Decimal

import pytest

from shop.notifications import SMS_TEMPLATES, format_money, plural, render_email, render_sms
from shop.orders import OrderStatus


@pytest.mark.parametrize(
    ("n", "word"),
    [
        (1, "товар"),
        (2, "товара"),
        (4, "товара"),
        (5, "товаров"),
        (11, "товаров"),
        (14, "товаров"),
        (21, "товар"),
        (22, "товара"),
        (100, "товаров"),
        (111, "товаров"),
    ],
)
def test_russian_plural(n, word):
    assert plural(n, "товар", "товара", "товаров") == word, f"для числа {n}"


def test_format_money_groups_thousands():
    assert format_money(Decimal("1234567.5")) == "1 234 567,50 руб."


def test_format_money_small_amount():
    assert format_money(Decimal("7")) == "7,00 руб."


def test_sms_for_new_order(order):
    assert render_sms(order) == "Заказ №1 принят: 5 товаров, к оплате 548,00 руб."


def test_sms_for_shipped_order_mentions_days(order):
    order.status = OrderStatus.SHIPPED
    assert render_sms(order, days=3) == "Заказ №1 отправлен, ждите в течение 3 дня."


def test_sms_for_cancelled_order(order):
    order.status = OrderStatus.CANCELLED
    assert render_sms(order) == "Заказ №1 отменён."


def test_every_status_has_a_template():
    assert set(OrderStatus) <= set(SMS_TEMPLATES)


def test_email_subject_and_body(order):
    subject, body = render_email(order, "Анна")
    assert subject == "Заказ №1: new"
    assert body.splitlines()[0] == "Здравствуйте, Анна!"
    assert "- Книга: 2 шт." in body
    assert body.endswith("Итого: 548,00 руб.")
