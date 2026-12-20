"""Пакет fintracker — трекер личных финансов."""

__version__ = "1.0.0"

from .analyzers import FinanceTracker
from .decorators import cache_result, count_calls, log_calls, measure_time
from .factories import (
    create_amount_filter,
    create_category_filter,
    create_date_range_filter,
    create_pipeline,
    create_type_filter,
)
from .pipeline import Processor

__all__ = [
    "__version__",
    "FinanceTracker",
    "Processor",
    "create_amount_filter",
    "create_category_filter",
    "create_date_range_filter",
    "create_type_filter",
    "create_pipeline",
    "log_calls",
    "count_calls",
    "measure_time",
    "cache_result",
]