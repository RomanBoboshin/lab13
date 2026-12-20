"""Тесты декораторов fintracker."""

import logging

import pytest
from src.fintracker.logger import LOGGER_NAME
from src.fintracker.decorators.tools import (
    cache_result,
    count_calls,
    log_calls,
    measure_time,
)


def test_log_calls_returns_result():
    @log_calls
    def add(a, b):
        return a + b

    assert add(2, 3) == 5


def test_log_calls_logs_via_logger(caplog):
    @log_calls
    def greet(name):
        return f"hi {name}"

    with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
        greet("world")

    assert any("greet" in record.message for record in caplog.records)


def test_count_calls_increments():
    @count_calls
    def f():
        return 1

    f()
    f()
    f()
    assert f.calls == 3


def test_count_calls_independent():
    @count_calls
    def f():
        return 1

    @count_calls
    def g():
        return 2

    f()
    f()
    g()
    assert f.calls == 2
    assert g.calls == 1


def test_count_calls_reset():
    @count_calls
    def f():
        return 1

    f()
    f()
    f.reset_calls()
    assert f.calls == 0


def test_measure_time_sets_last_duration():
    @measure_time
    def work():
        return 42

    assert work() == 42
    assert work.last_duration_ms >= 0.0


def test_cache_result_returns_cached_value():
    calls = {"n": 0}

    @cache_result
    def heavy(data):
        calls["n"] += 1
        return sum(data)

    first = heavy([1, 2, 3])
    second = heavy([1, 2, 3])
    assert first == second == 6
    assert calls["n"] == 1


def test_cache_result_cache_clear_forces_recompute():
    calls = {"n": 0}

    @cache_result
    def heavy(data):
        calls["n"] += 1
        return len(data)

    heavy([1, 2, 3])
    heavy.cache_clear()
    heavy([1, 2, 3])
    assert calls["n"] == 2


def test_functools_wraps_preserves_metadata():
    @log_calls
    def my_func(x):
        """My docstring."""
        return x * 2

    assert my_func.__name__ == "my_func"
    assert my_func.__doc__ == "My docstring."


@pytest.mark.parametrize("decorator", [log_calls, count_calls, measure_time, cache_result])
def test_decorators_preserve_name(decorator):
    @decorator
    def sample():
        return None

    assert sample.__name__ == "sample"

