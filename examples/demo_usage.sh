#!/usr/bin/env bash
set -e

echo "=== 1. Справка ==="
python main.py --help

echo "=== 2. process: фильтр по категории ==="
python main.py -i data/transactions.json -m process --category продукты

echo "=== 3. analyze: фильтр по сумме + verbose ==="
python main.py -i data/transactions.json -m analyze --min-amount 2000 -v

echo "=== 4. stats ==="
python main.py -i data/transactions.json -m stats

echo "=== 5. Комбинация фильтров ==="
python main.py -i data/transactions.json -m process --type expense --start 2026-11-06 --end 2026-11-12

echo "=== 6. CSV ==="
python main.py -i data/transactions.csv -m stats