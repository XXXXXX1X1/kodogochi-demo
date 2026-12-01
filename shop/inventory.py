"""Склад: остатки, резерв под заказы и списание при отгрузке."""


class OutOfStock(Exception):
    """На складе меньше товара, чем просят."""


class Inventory:
    def __init__(self, stock: dict[str, int] | None = None) -> None:
        self.stock: dict[str, int] = dict(stock or {})
        self.reserved: dict[str, int] = {}

    def available(self, sku: str) -> int:
        """Сколько можно резервировать: остаток минус то, что уже закреплено за заказами."""
        return self.stock.get(sku, 0) - self.reserved.get(sku, 0)

    def restock(self, sku: str, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("Поставка должна быть положительной")
        self.stock[sku] = self.stock.get(sku, 0) + quantity

    def reserve(self, sku: str, quantity: int) -> None:
        if quantity > self.available(sku):
            raise OutOfStock(f"{sku}: нужно {quantity}, доступно {self.available(sku)}")
        self.reserved[sku] = self.reserved.get(sku, 0) + quantity

    def release_stock(self, sku: str, quantity: int) -> None:
        """Снимает резерв, например при отмене заказа."""
        self.reserved[sku] = max(0, self.reserved.get(sku, 0) - quantity)

    def ship(self, sku: str, quantity: int) -> None:
        """Отгрузка: товар уходит со склада и перестаёт быть в резерве."""
        self.stock[sku] -= quantity
        self.release(sku, quantity)

    def low_stock(self, threshold: int = 5) -> list[str]:
        """Артикулы, доступный остаток которых не выше порога, по алфавиту."""
        return sorted(sku for sku in self.stock if self.available(sku) <= threshold)
