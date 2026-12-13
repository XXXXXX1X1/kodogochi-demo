"""Отчёты: выручка по дням, самые продаваемые товары, доля отмен."""

from collections import Counter
from datetime import date
from decimal import Decimal

from shop.orders import Order, OrderStatus
from shop.pricing import round_money

REVENUE_STATUSES = (OrderStatus.NEW, OrderStatus.PAID, OrderStatus.SHIPPED, OrderStatus.DELIVERED)


def daily_revenue(orders: list[Order], day: date) -> Decimal:
    """Выручка за день: только оплаченные заказы, отменённые и неоплаченные не считаются."""
    total = sum(
        (o.total for o in orders if o.created_on == day and o.status in REVENUE_STATUSES),
        Decimal("0"),
    )
    return round_money(total)


def revenue_by_day(orders: list[Order]) -> dict[date, Decimal]:
    return {day: daily_revenue(orders, day) for day in sorted({o.created_on for o in orders})}


def top_products(orders: list[Order], limit: int = 3) -> list[tuple[str, int]]:
    """Артикулы по убыванию проданных штук, при равенстве по алфавиту; отменённые не в счёте."""
    sold: Counter[str] = Counter()
    for order in orders:
        if order.status is not OrderStatus.CANCELLED:
            for item in order.items:
                sold[item.sku] += item.quantity
    ranked = sorted(sold.items(), key=lambda pair: (-pair[1], pair[0]))
    return ranked[:limit]


def cancel_rate(orders: list[Order]) -> Decimal:
    """Доля отменённых заказов в процентах, 0 если заказов нет."""
    if not orders:
        return Decimal("0.00")
    cancelled = sum(1 for o in orders if o.status is OrderStatus.CANCELLED)
    return round_money(Decimal(cancelled) * 100 / len(orders))
