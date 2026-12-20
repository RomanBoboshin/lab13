"""Граничные случаи и обработка исключений fintracker."""

import pytest

from src.fintracker.analyzers.analyzer import FinanceTracker
from src.fintracker.factories.transformers import (
    create_amount_filter,
    create_category_filter,
    create_date_range_filter,
    create_pipeline,
    create_type_filter,
)
from src.fintracker.pipeline.processor import Processor


def test_empty_input_to_each_factory():
    assert create_category_filter("продукты")([]) == []
    assert create_amount_filter(min_amount=0.0)([]) == []
    assert create_date_range_filter("2026-01-01", "2026-12-31")([]) == []
    assert create_type_filter("expense")([]) == []


def test_empty_input_to_pipeline_and_tracker():
    assert Processor([create_type_filter("expense")]).process([]) == []
    assert len(FinanceTracker([])) == 0
    assert "записей=0" in str(FinanceTracker([]))


def test_single_transaction_works(single_transaction):
    result = create_type_filter("expense")(single_transaction)
    assert len(result) == 1


def test_tracker_call_with_failing_operation_keeps_history(transactions):
    tracker = FinanceTracker(transactions)

    def failing(items):
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        tracker(failing)
    assert tracker.history() == []


def test_tracker_rejects_non_dict_items():
    with pytest.raises((TypeError, ValueError)):
        FinanceTracker(["not a dict"])


def test_pipeline_process_none_raises():
    with pytest.raises(TypeError):
        Processor([create_type_filter("expense")]).process(None)


def test_amount_filter_skips_record_without_amount():
    data = [
        {"category": "продукты", "date": "2026-11-10", "type": "expense"},
        {"amount": 1000.0, "category": "продукты", "date": "2026-11-10", "type": "expense"},
    ]
    result = create_amount_filter(min_amount=0.0)(data)
    assert len(result) == 1
    assert result[0]["amount"] == 1000.0


def test_date_filter_skips_record_with_bad_date():
    data = [
        {"amount": 100.0, "category": "x", "date": "not-a-date", "type": "expense"},
        {"amount": 200.0, "category": "x", "date": "2026-11-10", "type": "expense"},
    ]
    result = create_date_range_filter("2026-11-01", "2026-11-30")(data)
    assert len(result) == 1
    assert result[0]["amount"] == 200.0


def test_category_filter_raises_on_empty_category():
    with pytest.raises(ValueError, match="Категория"):
        create_category_filter("   ")


def test_amount_filter_raises_on_inverted_bounds():
    with pytest.raises(ValueError, match="max_amount"):
        create_amount_filter(min_amount=500.0, max_amount=100.0)


def test_date_range_filter_raises_on_inverted_range():
    with pytest.raises(ValueError, match="раньше"):
        create_date_range_filter("2026-11-20", "2026-11-01")


def test_date_range_filter_raises_on_bad_date():
    with pytest.raises(ValueError, match="Некорректная дата"):
        create_date_range_filter("2026-13-99", "2026-12-31")


def test_type_filter_raises_on_unknown_type():
    with pytest.raises(ValueError, match="Неизвестный тип"):
        create_type_filter("transfer")


def test_pipeline_raises_on_non_callable_step():
    with pytest.raises(TypeError, match="не вызываемый"):
        create_pipeline(["not a function"])


def test_tracker_average_expense_no_division_by_zero():
    tracker = FinanceTracker(
        [{"amount": 100.0, "category": "x", "date": "2026-11-10", "type": "income"}]
    )
    assert tracker.average_expense() == 0.0


def test_from_json_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        FinanceTracker.from_json(tmp_path / "missing.json")


def test_from_json_bad_json_raises(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{oops", encoding="utf-8")
    with pytest.raises(ValueError, match="Некорректный JSON"):
        FinanceTracker.from_json(bad)


def test_from_json_non_list_raises(tmp_path):
    wrong = tmp_path / "wrong.json"
    wrong.write_text('{"a": 1}', encoding="utf-8")
    with pytest.raises(ValueError, match="Ожидался список"):
        FinanceTracker.from_json(wrong)


def test_from_csv_skips_bad_rows(tmp_path):
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text(
        "amount,category,date,type\n"
        "not-a-number,продукты,2026-11-10,expense\n"
        "1000.0,продукты,2026-11-10,expense\n",
        encoding="utf-8",
    )
    tracker = FinanceTracker.from_csv(csv_file)
    assert len(tracker) == 1