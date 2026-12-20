"""CLI-интерфейс трекера личных финансов."""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from src.fintracker import __version__
from src.fintracker.analyzers.analyzer import FinanceTracker
from src.fintracker.decorators.tools import measure_time
from src.fintracker.factories.transformers import (
    create_amount_filter,
    create_category_filter,
    create_date_range_filter,
    create_type_filter,
)

from src.fintracker.pipeline.processor import Processor
from src.fintracker.logger import LOGGER_NAME, setup_logging
LOG_PATH = ROOT_DIR / "data" / "app.log"
logger = logging.getLogger(LOGGER_NAME)


class DataFormatError(Exception):
    """Ошибка формата входных данных."""


def load_data(path: Path) -> list[dict[str, Any]]:
    """Загрузить транзакции из JSON- или CSV-файла."""
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {path}")
    if path.is_dir():
        raise IsADirectoryError(f"Путь указывает на папку, а не на файл: {path}")

    if path.suffix.lower() == ".csv":
        tracker = FinanceTracker.from_csv(path)
        return tracker.transactions

    try:
        text = path.read_text(encoding="utf-8")
    except PermissionError as exc:
        raise PermissionError(f"Нет прав на чтение файла: {path}") from exc

    if text.strip() == "":
        logger.warning("Файл пустой: %s", path)
        return []

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DataFormatError(f"Битый JSON в файле {path}: {exc}") from exc

    if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
        raise DataFormatError(f"JSON должен быть списком объектов: {path}")
    return data


def save_data(path: Path, data: list[dict[str, Any]]) -> None:
    """Сохранить результат в JSON-файл."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except PermissionError as exc:
        raise PermissionError(f"Нет прав на запись в файл: {path}") from exc


def build_operations(args: argparse.Namespace) -> list:
    """Собрать список фильтров из аргументов CLI."""
    operations = []
    if args.category is not None:
        operations.append(create_category_filter(args.category))
    if args.min_amount is not None:
        operations.append(create_amount_filter(args.min_amount))
    if args.start is not None and args.end is not None:
        operations.append(create_date_range_filter(args.start, args.end))
    if args.tx_type is not None:
        operations.append(create_type_filter(args.tx_type))
    return operations


@measure_time
def mode_process(
    transactions: list[dict[str, Any]], args: argparse.Namespace
) -> list[dict[str, Any]]:
    """Применить фильтры конвейером и вернуть отфильтрованные транзакции."""
    operations = build_operations(args)
    if not operations:
        logger.info("Операции не заданы — возвращаю исходные данные")
        return transactions

    processor = Processor(operations)
    result = processor.process(transactions)
    logger.info("Обработано: %d -> %d записей", len(transactions), len(result))
    return result


def mode_analyze(
    transactions: list[dict[str, Any]], args: argparse.Namespace
) -> list[dict[str, Any]]:
    """Прогнать транзакции через анализатор и вывести сводку."""
    tracker = FinanceTracker(transactions)
    operations = build_operations(args)

    for op in operations:
        tracker(op)
        logger.info(
            "Анализатор применил: %s; размер: %d",
            getattr(op, "__name__", repr(op)),
            len(tracker),
        )

    print(f"Транзакций: {len(tracker)}")
    print(f"Доходы: {tracker.total_income():.2f}")
    print(f"Расходы: {tracker.total_expense():.2f}")
    print(f"Баланс: {tracker.balance():.2f}")
    print(f"Средний расход: {tracker.average_expense():.2f}")
    print(f"История операций: {tracker.history()}")

    return tracker.transactions


def mode_stats(
    transactions: list[dict[str, Any]], args: argparse.Namespace
) -> list[dict[str, Any]]:
    """Посчитать сводную статистику по всем транзакциям."""
    tracker = FinanceTracker(transactions)
    by_category = tracker.expenses_by_category()

    lines = [
        f"Всего транзакций: {len(tracker)}",
        f"Доходы: {tracker.total_income():.2f}",
        f"Расходы: {tracker.total_expense():.2f}",
        f"Баланс: {tracker.balance():.2f}",
        f"Средний расход: {tracker.average_expense():.2f}",
        "Расходы по категориям:",
    ]
    for category, amount in sorted(by_category.items(), key=lambda kv: -kv[1]):
        lines.append(f"  {category}: {amount:.2f}")

    for line in lines:
        print(line)

    return [
        {
            "total": len(tracker),
            "income": tracker.total_income(),
            "expense": tracker.total_expense(),
            "balance": tracker.balance(),
            "average_expense": tracker.average_expense(),
            "expenses_by_category": by_category,
        }
    ]


def parse_args(argv=None) -> argparse.Namespace:
    """Разобрать аргументы командной строки."""
    parser = argparse.ArgumentParser(
        description="CLI для анализа личных финансов (доходы/расходы)"
    )
    parser.add_argument(
        "-i", "--input", required=True,
        help="Путь к входному файлу (.json или .csv)",
    )
    parser.add_argument(
        "-o", "--output", default="data/output.json",
        help="Путь к выходному файлу",
    )
    parser.add_argument(
        "-m", "--mode", choices=["process", "analyze", "stats"],
        default="process", help="Режим работы",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Подробный вывод",
    )
    parser.add_argument(
        "--category", type=str, default=None,
        help="Фильтр по категории, например продукты",
    )
    parser.add_argument(
        "--min-amount", type=float, default=None,
        help="Минимальная сумма транзакции, например 2000",
    )
    parser.add_argument(
        "--start", type=str, default=None,
        help="Начало диапазона дат (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--end", type=str, default=None,
        help="Конец диапазона дат (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--type", dest="tx_type", choices=["income", "expense"],
        default=None, help="Тип транзакции",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    """Точка входа CLI; возвращает код выхода."""
    args = parse_args(argv)
    setup_logging(LOG_PATH, verbose=args.verbose)

    logger.info("Запуск fintracker v%s", __version__)
    logger.info("Аргументы: %s", vars(args))

    input_path = Path(args.input)
    output_path = Path(args.output)

    try:
        transactions = load_data(input_path)
    except FileNotFoundError as exc:
        logger.error(str(exc))
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    except IsADirectoryError as exc:
        logger.error(str(exc))
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    except PermissionError as exc:
        logger.error(str(exc))
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    except DataFormatError as exc:
        logger.error(str(exc))
        print(f"Ошибка формата: {exc}", file=sys.stderr)
        return 3
    except OSError as exc:
        logger.error(str(exc))
        print(f"Ошибка ввода-вывода: {exc}", file=sys.stderr)
        return 1

    logger.info("Загружен файл: %s (%d записей)", input_path, len(transactions))

    try:
        if args.mode == "process":
            result = mode_process(transactions, args)
        elif args.mode == "analyze":
            result = mode_analyze(transactions, args)
        else:
            result = mode_stats(transactions, args)
    except ValueError as exc:
        logger.error("Ошибка аргументов: %s", exc)
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2

    try:
        save_data(output_path, result)
    except PermissionError as exc:
        logger.error(str(exc))
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        logger.error(str(exc))
        print(f"Ошибка записи: {exc}", file=sys.stderr)
        return 2

    logger.info("Сохранено: %s (%d записей)", output_path, len(result))
    logger.info("Завершение работы")
    return 0


if __name__ == "__main__":
    sys.exit(main())