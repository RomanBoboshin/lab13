"""Тесты класса-анализатора FinanceTracker."""

import pytest

from src.fintracker.analyzers.analyzer import FinanceTracker
from src.fintracker.factories.transformers import (create_category_filter,create_type_filter,)


def test_tracker_len_returns_count(transactions):
    tracker = FinanceTracker(transactions)
    assert len(tracker) == 5


def test_tracker_call_applies_operation(transactions):
    tracker = FinanceTracker(transactions)
    tracker(create_type_filter("expense"))
    assert len(tracker) == 4
    assert all(item["type"] == "expense" for item in tracker)


def test_tracker_call_returns_self_for_chaining(transactions):
    tracker = FinanceTracker(transactions)
    assert tracker(create_type_filter("expense")) is tracker


def test_tracker_iter_yields_transactions(transactions):
    tracker = FinanceTracker(transactions)
    items = list(tracker)
    assert len(items) == 5
    assert items[0]["category"] == "зарплата"


def test_tracker_str_contains_name_not_address(transactions):
    text = str(FinanceTracker(transactions, name="test"))
    assert "FinanceTracker(" in text
    assert "0x" not in text


def test_tracker_str_empty_shows_zero(transactions):
    text = str(FinanceTracker([]))
    assert "FinanceTracker(" in text
    assert "записей=0" in text


def test_tracker_history_accumulates(transactions):
    tracker = FinanceTracker(transactions)
    tracker(create_type_filter("expense"))
    tracker(create_category_filter("продукты"))
    history = tracker.history()
    assert len(history) == 2
    assert "type_filter" in history[0]
    assert "category_filter" in history[1]


def test_tracker_history_returns_copy(transactions):
    tracker = FinanceTracker(transactions)
    history = tracker.history()
    history.append("fake")
    assert "fake" not in tracker.history()


def test_tracker_transactions_returns_copy(transactions):
    tracker = FinanceTracker(transactions)
    data = tracker.transactions
    data.append({"amount": 1.0, "category": "x", "date": "2026-01-01", "type": "expense"})
    assert len(tracker) == 5


def test_tracker_total_income(transactions):
    tracker = FinanceTracker(transactions)
    assert tracker.total_income() == pytest.approx(50000.0)


def test_tracker_total_expense(transactions):
    tracker = FinanceTracker(transactions)
    assert tracker.total_expense() == pytest.approx(24700.0)


def test_tracker_balance(transactions):
    tracker = FinanceTracker(transactions)
    assert tracker.balance() == pytest.approx(25300.0)


def test_tracker_expenses_by_category(transactions):
    tracker = FinanceTracker(transactions)
    by_category = tracker.expenses_by_category()
    assert by_category["продукты"] == pytest.approx(3500.0)
    assert by_category["аренда"] == pytest.approx(15000.0)
    assert by_category["транспорт"] == pytest.approx(1200.0)


def test_tracker_average_expense(transactions):
    tracker = FinanceTracker(transactions)
    assert tracker.average_expense() == pytest.approx(24700.0 / 4)


def test_tracker_average_expense_empty_returns_zero():
    tracker = FinanceTracker([])
    assert tracker.average_expense() == 0.0


def test_tracker_from_json_loads_transactions(json_file):
    tracker = FinanceTracker.from_json(json_file)
    assert len(tracker) == 5
    assert tracker.name == "transactions"


def test_tracker_from_json_raises_on_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        FinanceTracker.from_json(tmp_path / "missing.json")


def test_tracker_from_json_raises_on_bad_json(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ValueError, match="Некорректный JSON"):
        FinanceTracker.from_json(bad)


def test_tracker_from_json_raises_on_non_list(tmp_path):
    wrong = tmp_path / "wrong.json"
    wrong.write_text('{"a": 1}', encoding="utf-8")
    with pytest.raises(ValueError, match="Ожидался список"):
        FinanceTracker.from_json(wrong)