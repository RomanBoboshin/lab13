"""Общие фикстуры для тестов fintracker."""

import json
from pathlib import Path

import pytest

from src.fintracker.analyzers.analyzer import FinanceTracker


@pytest.fixture
def transactions() -> list[dict]:
    """Пять транзакций: 1 доход + 4 расхода в разных категориях."""
    return [
        {"amount": 50000.0, "category": "зарплата", "date": "2026-11-05", "type": "income"},
        {"amount": 15000.0, "category": "аренда", "date": "2026-11-06", "type": "expense"},
        {"amount": 3500.0, "category": "продукты", "date": "2026-11-10", "type": "expense"},
        {"amount": 1200.0, "category": "транспорт", "date": "2026-11-12", "type": "expense"},
        {"amount": 5000.0, "category": "развлечения", "date": "2026-11-15", "type": "expense"},
    ]


@pytest.fixture
def empty_transactions() -> list[dict]:
    """Пустой список транзакций."""
    return []


@pytest.fixture
def single_transaction() -> list[dict]:
    """Одна расходная транзакция."""
    return [
        {"amount": 1000.0, "category": "продукты", "date": "2026-11-10", "type": "expense"},
    ]


@pytest.fixture
def tracker(transactions) -> FinanceTracker:
    """Готовый FinanceTracker с транзакциями."""
    return FinanceTracker(transactions, name="test")


@pytest.fixture
def json_file(transactions, tmp_path: Path) -> Path:
    """Временный JSON-файл с тестовыми транзакциями."""
    path = tmp_path / "transactions.json"
    path.write_text(json.dumps(transactions, ensure_ascii=False), encoding="utf-8")
    return path