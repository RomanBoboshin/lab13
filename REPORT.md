# Итоговый проект: `fintracker-cli` — Трекер личных финансов

> Разработка профессиональной консольной утилиты
> Курс «Программирование на Python»

---

## 1. Титульная часть

| Поле | Значение                                  |
|---|-------------------------------------------|
| Название проекта | `fintracker-cli` — трекер личных финансов |
| Предметная область | № 2. Трекер личных финансов               |
| Автор | [Бобошин Роман]                           |
| Группа | [Ит-2]                                    |
| Репозиторий | [https://github.com/RomanBoboshin/lab13]  |
| Дата сдачи | 2026-12-23                                |
| Версия | 1.0.0                                     |

---

## 2. Описание предметной области

### 2.1. Что делает проект

Консольная утилита для учёта личных доходов и расходов. Пользователь хранит
транзакции в JSON-файле (дополнительно поддерживается CSV) и с помощью CLI
фильтрует их по категории, сумме, диапазону дат и типу, а также получает
сводку: доходы, расходы, баланс, средний расход и расходы по категориям.
Утилита работает в трёх режимах: `process`, `analyze`, `stats`.

### 2.2. Какие данные обрабатываются

| Поле | Тип | Описание |
|---|---|---|
| `amount` | `float` | сумма транзакции |
| `category` | `str` | категория (`продукты`, `аренда`, `транспорт` и т. п.) |
| `date` | `str` | дата в формате `YYYY-MM-DD` |
| `type` | `str` | тип транзакции: `income` или `expense` |

Формат входного файла: `.json` (основной), `.csv` (дополнительный).

Обоснование выбора формата: каждая запись содержит несколько разнотипных
полей (`float`, строки, дата), поэтому JSON удобнее и безопаснее, чем
построчный `.txt`. CSV добавлен как альтернативный источник для `from_csv`.

### 2.3. Пример входных данных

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

---

## 3. Архитектура проекта

### 3.1. Структура каталогов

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
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_factories.py
│   ├── test_decorators.py
│   ├── test_analyzers.py
│   ├── test_pipeline.py
│   └── test_edge_cases.py
└── examples/
    └── demo_usage.sh
```

### 3.2. Описание модулей

| Модуль | Назначение | Связь с ЛР |
|---|---|:---:|
| `factories/transformers.py` | Фабрики-замыкания фильтров и `create_pipeline` | ЛР 8 |
| `decorators/tools.py` | `@log_calls`, `@count_calls`, `@measure_time`, `@cache_result` | ЛР 8 |
| `analyzers/analyzer.py` | `FinanceTracker`: магические методы, `@classmethod`-конструкторы | ЛР 7, 9 |
| `pipeline/processor.py` | `Processor`: класс-конвейер последовательной обработки | ЛР 8 |
| `logger.py` | `setup_logging()`: консоль + файл, уровни | ЛР 11 |
| `main.py` | CLI через `argparse`, коды выхода, `pathlib` | ЛР 10 |
| `profile_project.py` | `cProfile`, `timeit`, сравнение режимов | ЛР 11 |
| `tests/` | 84 юнит-теста (pytest) | ЛР 12 |

### 3.3. Реализованные компоненты

Фабрики-замыкания:
- `create_category_filter(category)` — фильтр по категории (без учёта регистра);
- `create_amount_filter(min_amount, max_amount)` — фильтр по сумме;
- `create_date_range_filter(start, end)` — фильтр по диапазону дат;
- `create_type_filter(tx_type)` — фильтр по типу `income`/`expense`;
- `create_pipeline(transforms)` — объединение фильтров в конвейер.

Декораторы:
- `@log_calls` — логирование входа/выхода и ошибок;
- `@count_calls` — счётчик вызовов (`func.calls`, `func.reset_calls()`);
- `@measure_time` — замер времени (`func.last_duration_ms`);
- `@cache_result` — кэш по аргументам (`func.cache_clear()`).

Класс-методы:
- `FinanceTracker.from_json(path)` — создание из JSON-файла;
- `FinanceTracker.from_csv(path)` — создание из CSV-файла.

Магические методы:
- `__len__`, `__str__`, `__call__`, `__iter__`.

### 3.4. Аргументы CLI

| Аргумент | Короткий | Тип | Назначение |
|---|:---:|---|---|
| `--input` | `-i` | `str` | путь к входному файлу (обязательный) |
| `--output` | `-o` | `str` | путь к выходному файлу (`data/output.json`) |
| `--mode` | `-m` | `choice` | режим работы (`process`/`analyze`/`stats`) |
| `--verbose` | `-v` | флаг | подробный вывод (`DEBUG` в консоли) |
| `--category` | — | `str` | фильтр по категории |
| `--min-amount` | — | `float` | минимальная сумма |
| `--start` | — | `str` | начало диапазона дат (`YYYY-MM-DD`) |
| `--end` | — | `str` | конец диапазона дат (`YYYY-MM-DD`) |
| `--type` | — | `choice` | тип транзакции (`income`/`expense`) |

---

## 4. Результаты тестирования

### 4.1. Сводка тестов

| Показатель | Значение |
|---|:---:|
| Всего тестов | 84 |
| Пройдено | 84 |
| Провалено | 0 |
| Покрытие кода | 95% |

### 4.2. Вывод запуска тестов

```text
PS C:\Users\79048\PycharmProjects\lab13> python -m pytest tests/ -v
...
============================== 84 passed in 0.27s ==============================
```

### 4.3. Отчёт о покрытии кода

```text
PS C:\Users\79048\PycharmProjects\lab13> python -m coverage report
Name                                                  Stmts   Miss  Cover
-------------------------------------------------------------------------
src\__init__.py                                           0      0   100%
src\fintracker\__init__.py                                6      0   100%
src\fintracker\analyzers\__init__.py                      2      0   100%
src\fintracker\analyzers\analyzer.py                     91     10    89%
src\fintracker\decorators\__init__.py                     2      0   100%
src\fintracker\decorators\tools.py                       73      4    95%
src\fintracker\factories\__init__.py                      2      0   100%
src\fintracker\factories\transformers.py                 87      0   100%
src\fintracker\logger.py                                 20     16    20%
src\fintracker\pipeline\processor.py                     39      0   100%
tests\conftest.py                                        21      1    95%
tests\test_analyzers.py                                  83      0   100%
tests\test_decorators.py                                 82      2    98%
tests\test_edge_cases.py                                 78      0   100%
tests\test_factories.py                                  66      1    98%
tests\test_pipeline.py                                   43      0   100%
-------------------------------------------------------------------------
TOTAL                                                   697     34    95%
```



### 4.4. Что покрывают тесты

| Модуль | Количество тестов | Что проверяется |
|---|:---:|---|
| Фабрики | 23 | фильтрация, пустой ввод, граничные значения, параметризация, независимость, `create_pipeline` |
| Декораторы | 13 | `@log_calls`, `@count_calls`, `@measure_time`, `@cache_result`, `functools.wraps` |
| Класс-анализатор | 19 | `__len__`, `__iter__`, `__str__`, `__call__`, `history`, `from_json`, `from_csv` |
| Конвейер | 10 | `process`, `__len__`, `__iter__`, `__call__`, `from_transforms`, `add` |
| Граничные случаи | 19 | пустой ввод, битые записи, неверные границы, несуществующий файл, битый JSON/CSV |

---

## 5. Результаты профилирования

### 5.1. Профилирование через `cProfile`

Команда запуска:

```text
python profile_project.py
```

(внутри — 100 итераций `Processor.process` под `cProfile.Profile`).

Топ-5 функций по cumulative time:

| Функция | Вызовов | Общее время (сек) |
|---|:---:|:---:|
| `decorators/tools.py:25(wrapper)` | 100 | 0.006 |
| `pipeline/processor.py:50(process)` | 100 | 0.005 |
| `factories/transformers.py:129(type_filter)` | 100 | 0.001 |
| `factories/transformers.py:32(category_filter)` | 100 | 0.001 |
| `logging/__init__.py:1498(debug)` | 1100 | 0.001 |

Всего: 10913 вызовов за 0.006 с.

### 5.2. Профилирование через `timeit`

| Функция | 1000 вызовов (сек) | Один вызов (мс) |
|---|:---:|:---:|
| `category_filter` | 0.0020 | 0.0020 |
| `amount_filter` | 0.0011 | 0.0011 |
| `pipeline` (2 фильтра) | 0.0107 | 0.0107 |
| `FinanceTracker.balance` | 0.0033 | 0.0033 |

### 5.3. Сравнение режимов работы

Среднее за 10 запусков `main.py` на каждый режим:

| Режим | Время выполнения (мс) |
|---|:---:|
| `process` | 175.27 |
| `analyze` | 190.71 |
| `stats` | 207.91 |

Разница между режимами небольшая и в основном определяется временем
запуска интерпретатора и импорта модулей, а не объёмом данных (6 записей).

### 5.4. Узкое место и рекомендация по оптимизации

Найденное узкое место: накладные расходы логирования и многопроходность
конвейера. В `cProfile` 1100 вызовов `logging.debug` / `isEnabledFor` и
повторные `strip()`/`lower()` на каждой записи; `pipeline` в `timeit`
в 3–5 раз медленнее отдельных фильтров, так как каждый фильтр делает
отдельный проход по списку и заново парсит даты через `_parse_date`.

Рекомендация:
1. объединить условия фильтрации в один проход по данным (один цикл с
   проверкой всех условий вместо цепочки фильтров);
2. кэшировать разбор дат (`@functools.lru_cache` на `_parse_date`) или
   парсить даты один раз при загрузке;
3. нормализовать `category`/`type` (`strip().lower()`) заранее при загрузке
   и по возможности не вызывать `logger.debug` в горячих циклах без
   проверки `logger.isEnabledFor(logging.DEBUG)`.

---

## 6. Выводы

### 6.1. Что удалось

- Реализованы 4 фабрики-замыкания + `create_pipeline`, 4 декоратора
  (включая `@measure_time` и `@cache_result`), 2 `@classmethod`-конструктора
  (`from_json`, `from_csv`), магические методы `__len__`/`__str__`/`__call__`/`__iter__`.
- Полноценный CLI с 3 режимами, 4 доменными аргументами, `--verbose`,
  кодами выхода 0/1/2/3 и обработкой ошибок без трейсбеков.
- Логирование в консоль и `data/app.log` (уровни `DEBUG`/`INFO`/`WARNING`/`ERROR`,
  файл в режиме `a`).
- 84 юнит-теста (pytest, фикстуры, параметризация, `pytest.raises`) и
  покрытие 95% (требование ≥ 70%).
- Профилирование через `cProfile`, `timeit` и сравнение режимов.

### 6.2. Что не удалось / возникшие трудности


### 6.3. Что можно улучшить в будущем

- Добавить CI/CD через GitHub Actions (автозапуск pytest при push).
- Оформить `pyproject.toml` и установку через `pip install -e .`.
- Добавить интеграционные тесты CLI через `subprocess` с проверкой кодов
  выхода 0/1/2/3.
- Контейнеризировать проект через Docker.

---

## Приложение А. Примеры запуска

```text
python main.py --help
python main.py -i data/transactions.json -m process --category продукты
python main.py -i data/transactions.json -m process --min-amount 2000 -o data/output.json
python main.py -i data/transactions.json -m analyze --min-amount 2000 -v
python main.py -i data/transactions.json -m stats
python main.py -i data/transactions.csv -m stats
```

## Приложение Б. Пример содержимого `data/app.log`

```text
[2026-12-20 14:32:01] [INFO] Запуск fintracker v1.0.0
[2026-12-20 14:32:01] [INFO] Аргументы: {'input': 'data/transactions.json', 'mode': 'process', 'verbose': False, ...}
[2026-12-20 14:32:01] [INFO] Загружен файл: data/transactions.json (6 записей)
[2026-12-20 14:32:01] [DEBUG] Processor: старт, шагов=2, записей=6
[2026-12-20 14:32:01] [DEBUG] Processor: type_filter('expense'): 6 -> 5
[2026-12-20 14:32:01] [DEBUG] Processor: category_filter('продукты'): 5 -> 2
[2026-12-20 14:32:01] [INFO] Обработано: 6 -> 2 записей
[2026-12-20 14:32:01] [INFO] Сохранено: data/output.json (2 записей)
[2026-12-20 14:32:01] [INFO] Завершение работы
```



*Отчёт подготовлен в рамках итогового проекта курса «Программирование на Python».*