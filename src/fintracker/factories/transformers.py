"""Фабрики-замыкания для трекера личных финансов."""

from __future__ import annotations

import datetime as dt
import logging
from typing import Any, Callable, Iterable

logger = logging.getLogger(__name__)

Transaction = dict[str, Any]
Transform = Callable[[list[Transaction]], list[Transaction]]


def _parse_date(value: str) -> dt.date:
    """Разобрать дату в формате (YYYY-MM-DD)"""
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Некорректная дата: {value!r}. Ожидается формат YYYY-MM-DD"
        ) from exc


def create_category_filter(category: str) -> Transform:
    """Создать фильтр, оставляющий транзакции указанной категории."""
    if not category or not category.strip():
        raise ValueError("Категория не может быть пустой")

    target = category.strip().lower()

    def category_filter(transactions: list[Transaction]) -> list[Transaction]:
        """Отобрать транзакции категории target."""
        result = [
            item
            for item in transactions
            if str(item.get("category", "")).strip().lower() == target
        ]
        logger.debug(
            "category_filter: category=%r, осталось %d из %d",
            category,
            len(result),
            len(transactions),
        )
        return result

    category_filter.__name__ = f"category_filter({category!r})"
    return category_filter


def create_amount_filter(
    min_amount: float = 0.0,
    max_amount: float | None = None,
) -> Transform:
    """Создать фильтр по сумме транзакции."""
    if max_amount is not None and max_amount < min_amount:
        raise ValueError("max_amount не может быть меньше min_amount")

    def amount_filter(transactions: list[Transaction]) -> list[Transaction]:
        """Отобрать транзакции с суммой в заданном диапазоне."""
        result: list[Transaction] = []
        for item in transactions:
            raw = item.get("amount")
            try:
                amount = float(raw)
            except (TypeError, ValueError):
                logger.warning(
                    "amount_filter: пропущена запись с amount=%r", raw
                )
                continue
            if amount >= min_amount and (max_amount is None or amount <= max_amount):
                result.append(item)
        logger.debug(
            "amount_filter: [%s, %s], осталось %d из %d",
            min_amount,
            max_amount if max_amount is not None else "inf",
            len(result),
            len(transactions),
        )
        return result

    amount_filter.__name__ = f"amount_filter({min_amount}, {max_amount})"
    return amount_filter


def create_date_range_filter(start: str, end: str) -> Transform:
    """Создать фильтр по диапазону дат (включительно)."""
    start_date = _parse_date(str(start))
    end_date = _parse_date(str(end))
    if end_date < start_date:
        raise ValueError("Дата окончания раньше даты начала")

    def date_range_filter(transactions: list[Transaction]) -> list[Transaction]:
        """Отобрать транзакции, дата которых попадает в диапазон."""
        result: list[Transaction] = []
        for item in transactions:
            raw = item.get("date")
            try:
                date = _parse_date(str(raw))
            except ValueError:
                logger.warning(
                    "date_range_filter: пропущена запись с date=%r", raw
                )
                continue
            if start_date <= date <= end_date:
                result.append(item)
        logger.debug(
            "date_range_filter: %s..%s, осталось %d из %d",
            start_date,
            end_date,
            len(result),
            len(transactions),
        )
        return result

    date_range_filter.__name__ = f"date_range_filter({start}, {end})"
    return date_range_filter


def create_type_filter(tx_type: str) -> Transform:
    """Создать фильтр по типу транзакции income / expense"""
    allowed = {"income", "expense"}
    target = tx_type.strip().lower()
    if target not in allowed:
        raise ValueError(
            f"Неизвестный тип {tx_type!r}. Допустимо: {sorted(allowed)}"
        )

    def type_filter(transactions: list[Transaction]) -> list[Transaction]:
        """Отобрать транзакции нужного типа."""
        result = [
            item
            for item in transactions
            if str(item.get("type", "")).strip().lower() == target
        ]
        logger.debug(
            "type_filter: type=%r, осталось %d из %d",
            target,
            len(result),
            len(transactions),
        )
        return result

    type_filter.__name__ = f"type_filter({target!r})"
    return type_filter


def create_pipeline(transforms: Iterable[Transform]) -> Transform:
    """Объединить несколько фильтров в последовательный конвейер."""
    steps = list(transforms)
    for step in steps:
        if not callable(step):
            raise TypeError(f"Шаг конвейера не вызываемый: {step!r}")

    def pipeline(transactions: list[Transaction]) -> list[Transaction]:
        """Применить шаги конвейера по очереди."""
        current = list(transactions)
        logger.debug(
            "pipeline: старт, шагов=%d, записей=%d", len(steps), len(current)
        )
        for step in steps:
            name = getattr(step, "__name__", repr(step))
            before = len(current)
            current = step(current)
            logger.debug("pipeline: %s: %d -> %d", name, before, len(current))
        return current

    pipeline.__name__ = f"pipeline({len(steps)} шагов)"
    return pipeline