"""Доставка: стоимость по весу и зоне."""

from decimal import Decimal
from math import ceil

ZONE_RATES = {
    "city": Decimal("200"),
    "region": Decimal("450"),
    "country": Decimal("900"),
}
INCLUDED_WEIGHT_KG = Decimal("2")
PER_EXTRA_KG = Decimal("50")
FREE_DELIVERY_FROM = Decimal("5000")


def delivery_cost(weight_kg: Decimal, zone: str, order_total: Decimal = Decimal("0")) -> Decimal:
    """Базовая ставка зоны включает 2 кг, каждый следующий начатый кг стоит 50 руб."""
    if weight_kg <= 0:
        raise ValueError("Вес должен быть больше нуля")
    if order_total >= FREE_DELIVERY_FROM:
        return Decimal("0.00")
    base = ZONE_RATES[zone]
    extra_kg = max(0, ceil(weight_kg - INCLUDED_WEIGHT_KG))
    return (base + extra_kg * PER_EXTRA_KG).quantize(Decimal("0.01"))
