"""Декораторы проекта: логирование, счёт вызовов, тайминг, кэш"""

from __future__ import annotations

import functools
import logging
import time
from typing import Any, Callable, TypeVar

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def _summarize(value: Any) -> str:
    """Кратко описать аргумент для лога (без вывода всего списка)."""
    if isinstance(value, (list, tuple, set, frozenset, dict, str)):
        return f"{type(value).__name__}(len={len(value)})"
    return repr(value)


def log_calls(func: F) -> F:
    """Логировать вход, результат и время выполнения функции."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        parts = [_summarize(arg) for arg in args]
        parts.extend(f"{key}={_summarize(value)}" for key, value in kwargs.items())
        logger.debug("-> %s(%s)", func.__name__, ", ".join(parts))
        started = time.perf_counter()
        try:
            result = func(*args, **kwargs)
        except Exception:
            logger.error(
                "!! %s завершился с ошибкой", func.__name__, exc_info=True
            )
            raise
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.debug(
            "<- %s вернул %s за %.2f мс",
            func.__name__,
            _summarize(result),
            elapsed_ms,
        )
        return result

    return wrapper


def count_calls(func: F) -> F:
    """Подсчитывать количество вызовов функции."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        wrapper.calls += 1
        return func(*args, **kwargs)

    wrapper.calls = 0

    def reset_calls() -> None:
        """Сбросить счётчик вызовов в ноль."""
        wrapper.calls = 0

    wrapper.reset_calls = reset_calls
    return wrapper


def measure_time(func: F) -> F:
    """Измерять время выполнения функции и логировать его."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed_ms = (time.perf_counter() - started) * 1000
        wrapper.last_duration_ms = elapsed_ms
        logger.debug("%s: %.2f мс", func.__name__, elapsed_ms)
        return result

    wrapper.last_duration_ms = 0.0
    return wrapper


def _freeze(value: Any) -> Any:
    """Преобразовать значение в хешируемое (ключ кэша)."""
    if isinstance(value, dict):
        return tuple(sorted((key, _freeze(val)) for key, val in value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze(item) for item in value)
    return value


def cache_result(func: F) -> F:
    """Кэшировать результат функции по «замороженным» аргументам. """
    cache: dict[Any, Any] = {}

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        key = (_freeze(args), _freeze(kwargs))
        try:
            if key in cache:
                logger.debug("%s: результат взят из кэша", func.__name__)
                return cache[key]
        except TypeError:
            logger.warning(
                "%s: аргументы нехешируемы, кэш не используется",
                func.__name__,
            )
            return func(*args, **kwargs)
        result = func(*args, **kwargs)
        cache[key] = result
        return result

    wrapper.cache_clear = cache.clear
    return wrapper