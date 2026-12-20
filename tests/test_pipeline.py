"""Тесты класса-конвейера Processor."""

import pytest

from src.fintracker.factories.transformers import (
    create_amount_filter,
    create_category_filter,
    create_type_filter,
)
from src.fintracker.pipeline.processor import Processor


def test_pipeline_process_applies_all_steps(transactions):
    pipeline = Processor([
        create_type_filter("expense"),
        create_amount_filter(min_amount=2000.0),
    ])
    result = pipeline.process(transactions)
    assert len(result) == 3
    assert all(item["type"] == "expense" for item in result)
    assert all(float(item["amount"]) >= 2000.0 for item in result)


def test_pipeline_call_is_alias_for_process(transactions):
    pipeline = Processor([create_type_filter("expense")])
    assert pipeline(transactions) == pipeline.process(transactions)


def test_pipeline_len():
    pipeline = Processor([create_type_filter("expense"), create_category_filter("продукты")])
    assert len(pipeline) == 2


def test_pipeline_iter():
    ops = [create_type_filter("expense"), create_category_filter("продукты")]
    pipeline = Processor(ops)
    assert list(pipeline) == ops


def test_pipeline_empty_steps(transactions):
    assert Processor([]).process(transactions) == transactions


def test_pipeline_from_transforms(transactions):
    pipeline = Processor.from_transforms(
        create_type_filter("expense"),
        create_category_filter("продукты"),
    )
    assert len(pipeline) == 2
    assert len(pipeline.process(transactions)) == 1


def test_pipeline_add_returns_self():
    pipeline = Processor()
    step = create_type_filter("expense")
    assert pipeline.add(step) is pipeline
    assert len(pipeline) == 1


def test_pipeline_add_raises_on_non_callable():
    pipeline = Processor()
    with pytest.raises(TypeError, match="не вызываемый"):
        pipeline.add("not a function")


def test_pipeline_does_not_mutate_input(transactions):
    original = [dict(item) for item in transactions]
    Processor([create_type_filter("expense")]).process(transactions)
    assert transactions == original


def test_pipeline_str_lists_steps(transactions):
    pipeline = Processor([create_type_filter("expense")])
    text = str(pipeline)
    assert "Processor(" in text
    assert "шагов=1" in text