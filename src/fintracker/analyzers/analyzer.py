"""Класс-анализатор транзакций с альтернативными конструкторами."""

from __future__ import annotations
import csv
import json
import logging
from pathlib import Path
from typing import Any, Callable, Iterator

logger = logging.getLogger(__name__)

Transaction = dict[str, Any]
Operation = Callable[[list[Transaction]], list[Transaction]]


class FinanceTracker:
    """Хранит транзакции, историю операций и считает финансовые показатели."""

    def __init__(self,transactions: list[Transaction] | None = None,name: str = "FinanceTracker",) -> None:
        self._transactions: list[Transaction] = [dict(item) for item in (transactions or [])]
        self._name = name
        self._history: list[str] = []

    @property
    def name(self) -> str:
        """Имя трекера."""
        return self._name

    @property
    def transactions(self) -> list[Transaction]:
        """Копия списка транзакций."""
        return [dict(item) for item in self._transactions]

    def history(self) -> list[str]:
        """Копия истории применённых операций."""
        return list(self._history)

    def __len__(self) -> int:
        return len(self._transactions)

    def __iter__(self) -> Iterator[Transaction]:
        return iter(self._transactions)

    def __str__(self) -> str:
        return (
            f"FinanceTracker({self._name}, записей={len(self._transactions)}, "
            f"баланс={self.balance():.2f})"
        )

    def __call__(self, operation: Operation) -> "FinanceTracker":
        """Применить операцию к транзакциям и вернуть себя."""
        self._transactions = operation(self._transactions)
        self._history.append(getattr(operation, "__name__", repr(operation)))
        return self

    @classmethod
    def from_json(cls, path: str | Path) -> "FinanceTracker":
        """Создать трекер из JSON-файла со списком транзакций."""
        file_path = Path(path)
        try:
            raw = file_path.read_text(encoding="utf-8")
        except OSError as exc:
            logger.error("Не удалось прочитать %s: %s", file_path, exc)
            raise
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            logger.error("Некорректный JSON в %s: %s", file_path, exc)
            raise ValueError(f"Некорректный JSON в {file_path}") from exc
        if not isinstance(data, list):
            raise ValueError(f"Ожидался список транзакций в {file_path}")
        logger.info("Загружено %d транзакций из %s", len(data), file_path)
        return cls(data, name=file_path.stem)

    @classmethod
    def from_csv(cls, path: str | Path) -> "FinanceTracker":
        """Создать трекер из CSV-файла с колонками amount/category/date/type."""
        file_path = Path(path)
        try:
            with file_path.open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
        except OSError as exc:
            logger.error("Не удалось прочитать %s: %s", file_path, exc)
            raise
        transactions: list[Transaction] = []
        for row in rows:
            try:
                transactions.append({"amount": float(row["amount"]),"category": row["category"].strip(),"date": row["date"].strip(),"type": row["type"].strip().lower(),})
            except (KeyError, TypeError, ValueError) as exc:
                logger.warning("Пропущена некорректная строка %r: %s", row, exc)
        logger.info("Загружено %d транзакций из %s", len(transactions), file_path)
        return cls(transactions, name=file_path.stem)

    def total_income(self) -> float:
        """Сумма всех доходов."""
        return sum(
            float(item.get("amount", 0.0))
            for item in self._transactions
            if str(item.get("type", "")).lower() == "income"
        )

    def total_expense(self) -> float:
        """Сумма всех расходов."""
        return sum(
            float(item.get("amount", 0.0))
            for item in self._transactions
            if str(item.get("type", "")).lower() == "expense"
        )

    def balance(self) -> float:
        """Разница между доходами и расходами."""
        return self.total_income() - self.total_expense()

    def expenses_by_category(self) -> dict[str, float]:
        """Суммы расходов, сгруппированные по категориям."""
        result: dict[str, float] = {}
        for item in self._transactions:
            if str(item.get("type", "")).lower() != "expense":
                continue
            category = str(item.get("category", "")).strip() or "без категории"
            result[category] = result.get(category, 0.0) + float(
                item.get("amount", 0.0)
            )
        return result

    def average_expense(self) -> float:
        """Средняя сумма расходной транзакции (0.0, если расходов нет)."""
        expenses = [
            float(item.get("amount", 0.0))
            for item in self._transactions
            if str(item.get("type", "")).lower() == "expense"
        ]
        return sum(expenses) / len(expenses) if expenses else 0.0

    def to_json(self, path: str | Path) -> None:
        """Сохранить транзакции в JSON-файл."""
        file_path = Path(path)
        try:
            file_path.write_text(
                json.dumps(self._transactions, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            logger.error("Не удалось записать %s: %s", file_path, exc)
            raise
        logger.info("Сохранено %d транзакций в %s", len(self._transactions), file_path)