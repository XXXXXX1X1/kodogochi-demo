"""Корзина: позиции, количества, итоговая сумма."""

from dataclasses import dataclass
from decimal import Decimal

from shop.pricing import add_vat, apply_discount, bulk_percent, promo_percent, round_money


@dataclass
class Item:
    sku: str
    name: str
    price: Decimal
    quantity: int = 1
    weight_kg: Decimal = Decimal("0.5")

    @property
    def line_total(self) -> Decimal:
        """Сумма по позиции с оптовой скидкой за количество."""
        return apply_discount(self.price * self.quantity, bulk_percent(self.quantity))


class Cart:
    def __init__(self) -> None:
        self.items: list[Item] = []
        self.promo_code: str | None = None

    def add(self, item: Item) -> None:
        if item.quantity <= 0:
            raise ValueError("Количество должно быть положительным")
        for existing in self.items:
            if existing.sku == item.sku:
                existing.quantity += item.quantity
                return
        self.items.append(item)

    def remove(self, sku: str) -> None:
        self.items = [item for item in self.items if item.sku != sku]

    def is_empty(self) -> bool:
        return not self.items

    def total_quantity(self) -> int:
        return sum(item.quantity for item in self.items)

    def total_weight(self) -> Decimal:
        return sum((item.weight_kg * item.quantity for item in self.items), Decimal("0"))

    def subtotal(self) -> Decimal:
        return round_money(sum((item.line_total for item in self.items), Decimal("0")))

    def apply_promo(self, code: str) -> None:
        promo_percent(code)
        self.promo_code = code

    def total(self) -> Decimal:
        percent = promo_percent(self.promo_code) if self.promo_code is not None else Decimal("0")
        return add_vat(apply_discount(self.subtotal(), percent))
