"""Профилирование проекта fintracker: cProfile, timeit и сравнение режимов."""

import cProfile
import json
import pstats
import subprocess
import sys
import timeit
from io import StringIO
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from src.fintracker.analyzers.analyzer import FinanceTracker
from src.fintracker.factories.transformers import (
    create_amount_filter,
    create_category_filter,
    create_date_range_filter,
    create_pipeline,
    create_type_filter,
)
from src.fintracker.pipeline.processor import Processor

DATA_FILE = ROOT_DIR / "data" / "transactions.json"
PROFILE_PROF = ROOT_DIR / "data" / "profile.prof"
PROFILE_TXT = ROOT_DIR / "data" / "profile_report.txt"

DEFAULT_TRANSACTIONS = [
    {"amount": 50000.0, "category": "зарплата", "date": "2026-11-05", "type": "income"},
    {"amount": 15000.0, "category": "аренда", "date": "2026-11-06", "type": "expense"},
    {"amount": 3500.0, "category": "продукты", "date": "2026-11-10", "type": "expense"},
    {"amount": 1200.0, "category": "транспорт", "date": "2026-11-12", "type": "expense"},
    {"amount": 5000.0, "category": "развлечения", "date": "2026-11-15", "type": "expense"},
]


def load_transactions() -> list[dict]:
    """Загрузить транзакции из data/transactions.json или вернуть пример."""
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            print(f"Предупреждение: битый JSON в {DATA_FILE}, используется пример")
    return [dict(item) for item in DEFAULT_TRANSACTIONS]


def run_cprofile() -> None:
    """cProfile: 100 итераций конвейера фильтрации."""
    print("=" * 60)
    print("cProfile: Processor.process x 100 итераций")
    print("=" * 60)

    data = load_transactions()
    processor = Processor([
        create_type_filter("expense"),
        create_category_filter("продукты"),
        create_amount_filter(min_amount=1000.0),
        create_date_range_filter("2026-11-01", "2026-11-30"),
    ])

    pr = cProfile.Profile()
    pr.enable()
    for _ in range(100):
        processor.process(data)
    pr.disable()

    stream = StringIO()
    ps = pstats.Stats(pr, stream=stream).sort_stats("cumulative")
    ps.print_stats(20)
    report = stream.getvalue()
    print(report)

    PROFILE_TXT.parent.mkdir(parents=True, exist_ok=True)
    PROFILE_TXT.write_text(report, encoding="utf-8")
    pr.dump_stats(str(PROFILE_PROF))
    print(f"Текстовый отчёт:  {PROFILE_TXT}")
    print(f"Бинарный профиль: {PROFILE_PROF}")


def run_timeit() -> None:
    """timeit: 1000 вызовов фабрик, конвейера и анализатора."""
    print("\n" + "=" * 60)
    print("timeit: замер 1000 вызовов функций")
    print("=" * 60)

    data = load_transactions()
    category_filter = create_category_filter("продукты")
    amount_filter = create_amount_filter(min_amount=1000.0)
    processor = Processor([category_filter, amount_filter])
    tracker = FinanceTracker(data)

    t_category = timeit.timeit(lambda: category_filter(data), number=1000)
    t_amount = timeit.timeit(lambda: amount_filter(data), number=1000)
    t_pipeline = timeit.timeit(lambda: processor.process(data), number=1000)
    t_balance = timeit.timeit(lambda: tracker.balance(), number=1000)

    print(f"1000 x category_filter: {t_category:.4f} сек")
    print(f"1000 x amount_filter:   {t_amount:.4f} сек")
    print(f"1000 x pipeline:        {t_pipeline:.4f} сек")
    print(f"1000 x balance:         {t_balance:.4f} сек")


def run_modes(runs: int = 10) -> None:
    """Сравнить время работы режимов process/analyze/stats."""
    print("\n" + "=" * 60)
    print(f"Сравнение режимов CLI ({runs} запусков на режим)")
    print("=" * 60)

    input_file = DATA_FILE if DATA_FILE.exists() else ROOT_DIR / "data" / "transactions.json"
    if not input_file.exists():
        print(f"Файл {input_file} не найден — сравнение режимов пропущено")
        return

    for mode in ("process", "analyze", "stats"):
        total = 0.0
        for _ in range(runs):
            started = timeit.default_timer()
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT_DIR / "main.py"),
                    "-i", str(input_file),
                    "-m", mode,
                    "-o", str(ROOT_DIR / "data" / f"output_{mode}.json"),
                ],
                capture_output=True,
                check=False,
            )
            total += timeit.default_timer() - started
        avg_ms = total / runs * 1000
        print(f"{mode:8s}: {avg_ms:8.2f} мс (среднее за {runs} запусков)")


if __name__ == "__main__":
    run_cprofile()
    run_timeit()
    run_modes()