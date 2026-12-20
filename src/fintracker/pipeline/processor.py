"""Класс-конвейер для последовательной обработки транзакций."""

from __future__ import annotations

import logging
from typing import Any, Callable, Iterator

from src.fintracker.decorators import log_calls

logger = logging.getLogger(__name__)

Transaction = dict[str, Any]
Transform = Callable[[list[Transaction]], list[Transaction]]


class Processor:
    """Последовательно применяет набор преобразователей к списку транзакций."""

    def __init__(self, steps: list[Transform] | None = None) -> None:
        self._steps: list[Transform] = []
        for step in steps or []:
            self.add(step)

    def add(self, step: Transform) -> "Processor":
        """Добавить шаг конвейера и вернуть себя."""
        if not callable(step):
            raise TypeError(f"Шаг не вызываемый: {step!r}")
        self._steps.append(step)
        return self

    @classmethod
    def from_transforms(cls, *transforms: Transform) -> "Processor":
        """Создать конвейер из переданных преобразователей."""
        return cls(list(transforms))

    def __len__(self) -> int:
        return len(self._steps)

    def __iter__(self) -> Iterator[Transform]:
        return iter(self._steps)

    def __call__(self, transactions: list[Transaction]) -> list[Transaction]:
        """Запустить конвейер (синоним process)."""
        return self.process(transactions)

    def __str__(self) -> str:
        names = ", ".join(getattr(s, "__name__", repr(s)) for s in self._steps)
        return f"Processor(шагов={len(self._steps)}: [{names}])"

    @log_calls
    def process(self, transactions: list[Transaction]) -> list[Transaction]:
        """Применить все шаги конвейера по порядку."""
        current = list(transactions)
        logger.debug(
            "Processor: старт, шагов=%d, записей=%d", len(self._steps), len(current)
        )
        for step in self._steps:
            name = getattr(step, "__name__", repr(step))
            before = len(current)
            current = step(current)
            logger.debug("Processor: %s: %d -> %d", name, before, len(current))
        return current