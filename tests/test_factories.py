"""Тесты фабрик-замыканий трекера личных финансов."""

import pytest

from src.fintracker.factories.transformers import (
    create_amount_filter,
    create_category_filter,
    create_date_range_filter,
    create_pipeline,
    create_type_filter,
)


def test_category_filter_leaves_only_matching(transactions):
    result = create_category_filter("продукты")(transactions)
    assert len(result) == 1
    assert result[0]["category"] == "продукты"


def test_category_filter_empty_input(empty_transactions):
    assert create_category_filter("продукты")(empty_transactions) == []


def test_category_filter_case_insensitive(transactions):
    upper = create_category_filter("ПРОДУКТЫ")(transactions)
    lower = create_category_filter("продукты")(transactions)
    assert upper == lower

@pytest.mark.parametrize("threshold, expected", [(0.0, 5), (2000.0, 4), (15000.0, 2), (100000.0, 0)])
def test_amount_filter_parametrized(transactions, threshold, expected):
    assert len(create_amount_filter(min_amount=threshold)(transactions)) == expected
def test_amount_filter_leaves_above_threshold(transactions):
    result = create_amount_filter(min_amount=2000.0)(transactions)
    assert len(result) == 4
    assert all(float(item["amount"]) >= 2000.0 for item in result)


def test_amount_filter_boundary_inclusive(transactions):
    result = create_amount_filter(min_amount=3500.0)(transactions)
    assert any(float(item["amount"]) == 3500.0 for item in result)


def test_amount_filter_upper_bound(transactions):
    result = create_amount_filter(min_amount=0.0, max_amount=3500.0)(transactions)
    assert all(float(item["amount"]) <= 3500.0 for item in result)


def test_date_range_filter_inclusive_bounds(transactions):
    result = create_date_range_filter("2026-11-06", "2026-11-12")(transactions)
    assert len(result) == 3


def test_type_filter_leaves_only_expenses(transactions):
    result = create_type_filter("expense")(transactions)
    assert len(result) == 4
    assert all(item["type"] == "expense" for item in result)


def test_factories_independent():
    first = create_category_filter("продукты")
    second = create_category_filter("аренда")
    data = [
        {"amount": 100.0, "category": "продукты", "date": "2026-11-10", "type": "expense"},
        {"amount": 200.0, "category": "аренда", "date": "2026-11-06", "type": "expense"},
    ]
    assert len(first(data)) == 1
    assert len(second(data)) == 1
    assert first(data)[0]["category"] == "продукты"
    assert second(data)[0]["category"] == "аренда"


def test_pipeline_applies_steps_in_order(single_transaction):
    pipeline = create_pipeline([
        create_type_filter("expense"),
        create_category_filter("продукты"),
        create_amount_filter(min_amount=500.0),
    ])
    result = pipeline(single_transaction)
    assert len(result) == 1
    assert result[0]["amount"] == 1000.0


def test_pipeline_empty_steps(transactions):
    pipeline = create_pipeline([])
    assert pipeline(transactions) == transactions


@pytest.mark.parametrize(
    "category, expected",
    [
        ("продукты", 1),
        ("аренда", 1),
        ("транспорт", 1),
        ("несуществующая", 0),
    ],
)
def test_category_filter_parametrized(transactions, category, expected):
    assert len(create_category_filter(category)(transactions)) == expected


@pytest.mark.parametrize("threshold, expected", [(0.0, 5), (2000.0, 4), (15000.0, 2), (100000.0, 0)])
def test_amount_filter_parametrized(transactions, threshold, expected):
    assert len(create_amount_filter(min_amount=threshold)(transactions)) == expected


def test_amount_filter_raises_on_inverted_bounds():
    with pytest.raises(ValueError, match="max_amount"):
        create_amount_filter(min_amount=500.0, max_amount=100.0)


def test_date_filter_raises_on_inverted_range():
    with pytest.raises(ValueError, match="раньше"):
        create_date_range_filter("2026-11-20", "2026-11-01")


def test_type_filter_raises_on_unknown_type():
    with pytest.raises(ValueError, match="Неизвестный тип"):
        create_type_filter("transfer")


def test_category_filter_raises_on_empty_string():
    with pytest.raises(ValueError, match="Категория"):
        create_category_filter("   ")