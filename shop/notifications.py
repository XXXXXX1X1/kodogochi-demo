"""Уведомления клиентам: тексты SMS и писем по статусу заказа, русские числа и деньги."""

from decimal import Decimal

from shop.orders import Order, OrderStatus

SMS_TEMPLATES = {
    OrderStatus.NEW: "Заказ №{id} принят: {items}, к оплате {total}",
    OrderStatus.PAID: "Заказ №{id} оплачен. Скоро отправим.",
    OrderStatus.SHIPPED: "Заказ №{id} отправлен, ждите в течение {days}.",
    OrderStatus.DELIVERED: "Заказ №{id} доставлен. Спасибо, что выбрали нас!",
    OrderStatus.CANCELLED: "Заказ №{id} отменён.",
}


def plural(n: int, one: str, few: str, many: str) -> str:
    """Форма слова для числа: 1 товар, 2 товара, 5 товаров, 11 товаров, 21 товар."""
    if n % 100 in range(11, 15):
        return many
    if n % 10 == 1:
        return one
    if 2 <= n % 10 <= 4:
        return few
    return many


def format_money(value: Decimal) -> str:
    """1234.5 -> «1 234,50 руб.»"""
    whole, cents = f"{value:.2f}".split(".")
    groups = f"{int(whole):,}".replace(",", " ")
    return f"{groups},{cents} руб."


def count_phrase(n: int, one: str, few: str, many: str) -> str:
    return f"{n} {plural(n, one, few, many)}"


def render_sms(order: Order, days: int = 1) -> str:
    items = sum(item.quantity for item in order.items)
    return SMS_TEMPLATES[order.status].format(
        id=order.id,
        items=count_phrase(items, "товар", "товара", "товаров"),
        total=format_money(order.total),
        days=count_phrase(days, "день", "дня", "дней"),
    )


def render_email(order: Order, customer: str) -> tuple[str, str]:
    """Тема и тело письма: приветствие, статус и список позиций."""
    subject = f"Заказ №{order.id}: {order.status.value}"
    lines = [f"Здравствуйте, {customer}!", render_sms(order), ""]
    lines += [f"- {item.name}: {item.quantity} шт." for item in order.items]
    lines.append(f"Итого: {format_money(order.total)}")
    return subject, "\n".join(lines)
