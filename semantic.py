"""Семантический анализ: проверяем таблицу, столбцы и типы значений."""

import re
from decimal import Decimal
from pathlib import Path

from lexer import NUMBER
from parser import Condition, Logic, Query


def find_table(folder: Path, name: str) -> Path:
    for path in folder.glob("*.csv"):
        if path.stem.casefold() == name.casefold() and path.is_file():
            return path
    raise ValueError(f"Семантическая ошибка: таблица {name!r} не найдена")


def analyze(query: Query, headers: list[str], rows: list[list[str]]) -> set[str]:
    names = {name.casefold(): name for name in headers}
    if not headers or "" in names or len(names) != len(headers):
        raise ValueError("Ошибка CSV: заголовки должны быть непустыми и уникальными")

    def resolve(name: str) -> str:
        if name.casefold() not in names:
            raise ValueError(f"Семантическая ошибка: неизвестный столбец {name!r}")
        return names[name.casefold()]

    query.columns = [resolve(name) for name in query.columns or headers]
    query.order = [(resolve(name), desc) for name, desc in query.order]

    numeric = set()
    empty = set()
    for i, name in enumerate(headers):
        values = [row[i] for row in rows if row[i] != ""]
        if not values:
            empty.add(name)
        elif all(re.fullmatch(NUMBER, value) for value in values):
            numeric.add(name)

    def check(condition: Condition) -> None:
        if isinstance(condition, Logic):
            check(condition.left)
            check(condition.right)
            return
        condition.column = resolve(condition.column)
        name = condition.column
        if name not in empty and (name in numeric) != isinstance(
            condition.value, Decimal
        ):
            expected = "число" if name in numeric else "строка в одинарных кавычках"
            raise ValueError(f"Семантическая ошибка: для {name!r} требуется {expected}")

    if query.where:
        check(query.where)
    return numeric
