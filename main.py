"""Чтение CSV, выполнение запроса и запись результата."""

import csv
import operator
from decimal import Decimal
from pathlib import Path

from lexer import tokenize
from parser import Condition, Logic, Parser
from semantic import analyze, find_table

FOLDER = Path(__file__).resolve().parent
OPERATORS = {
    "=": operator.eq,
    "!=": operator.ne,
    "<>": operator.ne,
    "<": operator.lt,
    ">": operator.gt,
    "<=": operator.le,
    ">=": operator.ge,
}


def load_csv(path: Path) -> tuple[list[str], list[list[str]]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        sample = file.readline()
        file.seek(0)
        try:
            delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
        except csv.Error:
            delimiter = ","
        reader = csv.reader(file, delimiter=delimiter, strict=True)
        headers = [name.strip() for name in next(reader, [])]
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(headers):
                raise ValueError(
                    f"Ошибка CSV: неверное число полей в строке {reader.line_num}"
                )
            rows.append(row)
        return headers, rows


def matches(condition: Condition, row: dict) -> bool:
    if isinstance(condition, Logic):
        if condition.op == "AND":
            return matches(condition.left, row) and matches(condition.right, row)
        return matches(condition.left, row) or matches(condition.right, row)
    value = row[condition.column]
    return value is not None and OPERATORS[condition.op](value, condition.value)


def format_table(headers: list[str], rows: list[list[str]]) -> str:
    table = [
        [
            cell.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
            for cell in row
        ]
        for row in [headers, *rows]
    ]
    widths = [max(map(len, column)) for column in zip(*table)]
    lines = [
        " | ".join(v.ljust(w) for v, w in zip(row, widths)).rstrip() for row in table
    ]
    lines.insert(1, "-+-".join("-" * w for w in widths))
    return "\n".join(lines)


def execute(sql: str, folder: Path = FOLDER) -> str:
    query = Parser(tokenize(sql)).parse()
    headers, rows = load_csv(find_table(folder, query.table))
    numeric = analyze(query, headers, rows)

    # Сравниваем числа по значению, а выводим исходное написание из CSV.
    result = []
    for row in rows:
        values = {}
        for name, text in zip(headers, row):
            values[name] = Decimal(text) if name in numeric and text else text or None
        if query.where is None or matches(query.where, values):
            result.append((values, row))

    # Стабильная сортировка от последнего ключа к первому. Пропуски в конце.
    for name, desc in reversed(query.order):
        filled = [pair for pair in result if pair[0][name] is not None]
        empty = [pair for pair in result if pair[0][name] is None]
        filled.sort(key=lambda pair, key=name: pair[0][key], reverse=desc)
        result = filled + empty

    indices = [headers.index(name) for name in query.columns]
    selected = [[row[i] for i in indices] for _, row in result]
    return format_table(query.columns, selected)


def main(folder: Path = FOLDER, sql: str | None = None) -> tuple[bool, str]:
    """Выполняет запрос из файла или редактора и возвращает статус и текст вывода."""
    success = False
    try:
        source = folder / "input.txt"
        if sql is None:
            sql = source.read_text(encoding="utf-8-sig")
        else:
            source.write_text(sql, encoding="utf-8")
        if not sql.strip():
            raise ValueError("Введите SQL-запрос, например SELECT * FROM students;")
        output = execute(sql, folder)
        success = True
    except RecursionError:
        output = "Ошибка: слишком сложное условие WHERE"
    except csv.Error as error:
        output = f"Ошибка CSV: {error}"
    except UnicodeError:
        output = "Ошибка кодировки: сохраните файлы в UTF-8."
    except OSError as error:
        output = f"Ошибка доступа к файлу {error.filename}: {error.strerror}"
    except ValueError as error:
        output = str(error)
    (folder / "output.txt").write_text(output + "\n", encoding="utf-8")
    return success, output


if __name__ == "__main__":
    main()
