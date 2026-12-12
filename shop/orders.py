"""Заказы: оформление и статусы new -> paid -> shipped -> delivered / cancelled."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum

from shop.cart import Cart, Item
from shop.delivery import delivery_cost
from shop.inventory import Inventory, OutOfStock


class OrderStatus(Enum):
    NEW = "new"
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


ALLOWED_TRANSITIONS = {
    OrderStatus.NEW: {OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAID: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.DELIVERED, OrderStatus.CANCELLED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


class InvalidTransition(Exception):
    """Заказ нельзя перевести в этот статус из текущего."""


@dataclass
class Order:
    id: int
    items: list[Item]
    goods_total: Decimal
    delivery: Decimal
    zone: str
    created_on: date
    status: OrderStatus = OrderStatus.NEW
    history: list[OrderStatus] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.history = [self.status]

    @property
    def total(self) -> Decimal:
        return self.goods_total + self.delivery

    def transition(self, new_status: OrderStatus) -> None:
        if new_status not in ALLOWED_TRANSITIONS[self.status]:
            raise InvalidTransition(
                f"Заказ №{self.id}: {self.status.value} -> {new_status.value} нельзя"
            )
        self.status = new_status
        self.history.append(new_status)


def place_order(
    order_id: int, cart: Cart, zone: str, inventory: Inventory, created_on: date
) -> Order:
    """Резервирует товары и считает доставку; если чего-то не хватает, резерв не остаётся."""
    if cart.is_empty():
        raise ValueError("Корзина пуста")
    reserved: list[Item] = []
    try:
        for item in cart.items:
            inventory.reserve(item.sku, item.quantity)
            reserved.append(item)
    except OutOfStock:
        for item in reserved:
            inventory.release(item.sku, item.quantity)
        raise
    delivery = delivery_cost(cart.total_weight(), zone, cart.subtotal())
    return Order(order_id, list(cart.items), cart.total(), delivery, zone, created_on)


def ship_order(order: Order, inventory: Inventory) -> None:
    order.transition(OrderStatus.SHIPPED)
    for item in order.items:
        inventory.ship(item.sku, item.quantity)


def cancel_order(order: Order, inventory: Inventory) -> None:
    order.transition(OrderStatus.CANCELLED)
    for item in order.items:
        inventory.release(item.sku, item.quantity)
