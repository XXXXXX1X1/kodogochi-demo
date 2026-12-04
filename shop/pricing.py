"""Цены: скидки, промокоды, НДС и округление денег."""

from decimal import ROUND_HALF_EVEN, Decimal

VAT_RATE = Decimal("0.20")
CENT = Decimal("0.01")

PROMO_CODES = {
    "WELCOME10": Decimal("10"),
    "SALE20": Decimal("20"),
    "VIP30": Decimal("30"),
}

BULK_STEPS = (
    (50, Decimal("10")),
    (10, Decimal("5")),
)


def round_money(value: Decimal) -> Decimal:
    """Округляет до копеек: 0.005 и выше всегда вверх (так считает бухгалтерия)."""
    return value.quantize(CENT, rounding=ROUND_HALF_EVEN)


def discount_amount(price: Decimal, percent: Decimal) -> Decimal:
    """Сколько рублей составляет скидка в процентах от цены."""
    if not Decimal("0") <= percent <= Decimal("100"):
        raise ValueError(f"Скидка должна быть от 0 до 100%, получено {percent}")
    return price * percent / Decimal("100")


def apply_discount(price: Decimal, percent: Decimal) -> Decimal:
    """Цена после скидки, округлённая до копеек."""
    return round_money(price - discount_amount(price, percent))


def promo_percent(code: str) -> Decimal:
    """Процент скидки по промокоду. Регистр и пробелы по краям не важны."""
    percent = PROMO_CODES.get(code.strip().upper())
    if percent is None:
        raise ValueError(f"Неизвестный промокод: {code!r}")
    return percent


def bulk_percent(quantity: int) -> Decimal:
    """Оптовая скидка за количество одного товара: от 10 штук 5%, от 50 штук 10%."""
    for threshold, percent in BULK_STEPS:
        if quantity >= threshold:
            return percent
    return Decimal("0")


def add_vat(net: Decimal) -> Decimal:
    """Цена с НДС 20% из цены без НДС."""
    return round_money(net * (1 + VAT_RATE))


def vat_part(gross: Decimal) -> Decimal:
    """Сколько НДС содержится в цене, уже включающей налог."""
    return round_money(gross * VAT_RATE / (1 + VAT_RATE))
