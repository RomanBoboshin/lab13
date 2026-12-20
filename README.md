# fintracker-cli

![Python](https://img.shields.io/badge/python-3.10%2B-blue)

CLI-утилита для учёта личных финансов: доходов, расходов, фильтрации транзакций и расчёта статистики.

- **Автор:** [Фамилия Имя]
- **Группа:** [номер группы]
- **Репозиторий:** [https://github.com/username/fintracker-cli]
- **Версия:** 1.0.0

## Предметная область

Система управления личными финансами (вариант № 2).  
Данные — список словарей с полями `amount`, `category`, `date`, `type`.  
Формат входного файла: `.json` (дополнительно поддерживается `.csv`).

Утилита позволяет:
- фильтровать транзакции по категории, сумме, диапазону дат и типу;
- считать доходы, расходы, баланс и средний расход;
- группировать расходы по категориям;
- работать в режимах `process`, `analyze` и `stats`.

## Структура проекта

```text
fintracker-cli/
├── README.md
├── REPORT.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── main.py
├── profile_project.py
├── data/
│   ├── transactions.json
│   ├── transactions.csv
│   ├── output.json
│   └── app.log
├── src/
│   └── fintracker/
│       ├── __init__.py
│       ├── logger.py
│       ├── factories/
│       │   ├── __init__.py
│       │   └── transformers.py
│       ├── decorators/
│       │   ├── __init__.py
│       │   └── tools.py
│       ├── analyzers/
│       │   ├── __init__.py
│       │   └── analyzer.py
│       └── pipeline/
│           ├── __init__.py
│           └── processor.py
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── test_factories.py
    ├── test_decorators.py
    ├── test_analyzers.py
    ├── test_pipeline.py
    └── test_edge_cases.py
```

## Формат входного файла

`data/transactions.json` — JSON-массив объектов:

```json
[
  {
    "amount": 50000.0,
    "category": "зарплата",
    "date": "2026-11-05",
    "type": "income"
  },
  {
    "amount": 15000.0,
    "category": "аренда",
    "date": "2026-11-06",
    "type": "expense"
  },
  {
    "amount": 3500.0,
    "category": "продукты",
    "date": "2026-11-10",
    "type": "expense"
  }
]
```

Поля:
- `amount` — сумма транзакции (`float`);
- `category` — категория (`str`);
- `date` — дата в формате `YYYY-MM-DD`;
- `type` — `income` или `expense`.

CSV-файл `data/transactions.csv` использует заголовок `amount,category,date,type`.

## Установка

```text
git clone [ссылка на репозиторий]
cd fintracker-cli
```

Внешних runtime-зависимостей нет, нужен Python 3.10+.  
Для тестов:

```text
python -m pip install pytest coverage
```

## Аргументы CLI

| Аргумент | Короткий | Тип | Назначение |
|---|---|---|---|
| `--input` | `-i` | `str` | путь к входному файлу (обязательный) |
| `--output` | `-o` | `str` | путь к выходному файлу (по умолчанию `data/output.json`) |
| `--mode` | `-m` | `choice` | режим: `process`, `analyze`, `stats` |
| `--verbose` | `-v` | флаг | подробный вывод (`DEBUG` в консоли) |
| `--category` | — | `str` | фильтр по категории |
| `--min-amount` | — | `float` | минимальная сумма |
| `--start` | — | `str` | начало диапазона дат (`YYYY-MM-DD`) |
| `--end` | — | `str` | конец диапазона дат (`YYYY-MM-DD`) |
| `--type` | — | `choice` | тип транзакции: `income` / `expense` |

## Примеры запуска

```text
python main.py --help

python main.py -i data/transactions.json -m process --category продукты

python main.py -i data/transactions.json -m process --min-amount 2000 -o data/output.json

python main.py -i data/transactions.json -m analyze --min-amount 2000 -v

python main.py -i data/transactions.json -m stats

python main.py -i data/transactions.csv -m stats
```

## Режимы работы

- `process` — применяет фильтры через `Processor` и сохраняет результат.
- `analyze` — применяет фильтры через `FinanceTracker`, выводит сводку и историю операций.
- `stats` — выводит общую статистику и расходы по категориям.

## Коды выхода

- `0` — успех;
- `1` — ошибка входного файла (не найден, папка, нет прав);
- `2` — ошибка записи или некорректные аргументы;
- `3` — ошибка формата входных данных.

## Логирование

Модуль `logging`, настройка в `src/fintracker/logger.py`, функция `setup_logging()`.

- Вывод в консоль и файл `data/app.log`.
- Файл открывается в режиме `a` (дозапись).
- Уровни: `DEBUG`, `INFO`, `WARNING`, `ERROR`.
- Без `-v` в консоль пишутся `INFO`, `WARNING`, `ERROR`.
- С `-v` в консоль пишется всё, включая `DEBUG`.
- В файл всегда пишутся все уровни.

## Профилирование

Запуск:

```text
python profile_project.py
```

Скрипт выполняет:
- `cProfile` — 100 итераций `Processor.process`, отчёт в `data/profile_report.txt` и `data/profile.prof`;
- `timeit` — 1000 вызовов фильтров, конвейера и `FinanceTracker.balance()`;
- сравнение режимов `process`, `analyze`, `stats` через запуск `main.py`.

## Тестирование

```text
python -m pytest tests/ -v
```

Текущий результат: **84 passed**.

Тесты покрывают:
- фабрики фильтров (`create_category_filter`, `create_amount_filter`, `create_date_range_filter`, `create_type_filter`, `create_pipeline`);
- декораторы (`@log_calls`, `@count_calls`, `@measure_time`, `@cache_result`, `functools.wraps`);
- класс `FinanceTracker` (`__len__`, `__iter__`, `__str__`, `__call__`, `history`, `from_json`, `from_csv`);
- конвейер `Processor` (`process`, `__len__`, `__iter__`, `__call__`, `from_transforms`);
- граничные случаи: пустой список, отсутствующий `amount`, битая дата, неверные границы, неизвестный тип, несуществующий файл, битый JSON.

## Покрытие кода

```text
python -m coverage run -m pytest tests/ -v
python -m coverage report
python -m coverage html
```

Текущее покрытие: **TOTAL 95%**.  
Требование проекта: не менее 70%.  
HTML-отчёт: `htmlcov/index.html`.

## Зависимости

`requirements.txt`:

```text
pytest>=7.0
coverage>=7.0


