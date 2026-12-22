"""Лексический анализ: разбиваем запрос на токены."""

import re
from dataclasses import dataclass

KEYWORDS = {"SELECT", "FROM", "WHERE", "AND", "OR", "ORDER", "BY", "ASC", "DESC"}
NUMBER = r"[+-]?[0-9]+(?:\.[0-9]+)?"
PATTERN = re.compile(
    rf"(?P<SPACE>\s+)|(?P<NUMBER>{NUMBER})|(?P<NAME>[^\W\d]\w*)"
    r"|(?P<STRING>'(?:[^']|'')*')|(?P<QUOTED>\"(?:[^\"]|\"\")+\")"
    r"|(?P<OP><=|>=|<>|!=|[=<>])|(?P<SYMBOL>[*,();])"
)


@dataclass
class Token:
    kind: str
    value: str
    pos: int


def tokenize(sql: str) -> list[Token]:
    tokens = []
    pos = 0
    while pos < len(sql):
        match = PATTERN.match(sql, pos)
        if not match:
            raise ValueError(f"Лексическая ошибка на позиции {pos + 1}: {sql[pos]!r}")
        kind = match.lastgroup
        value = match.group()
        if kind == "NAME" and value.upper() in KEYWORDS:
            kind = value.upper()
        elif kind == "SYMBOL":
            kind = value
        elif kind == "QUOTED":
            kind = "NAME"
            value = value[1:-1].replace('""', '"')
        elif kind == "STRING":
            value = value[1:-1].replace("''", "'")
        if kind != "SPACE":
            tokens.append(Token(kind, value, pos + 1))
        pos = match.end()
    tokens.append(Token("EOF", "", pos + 1))
    return tokens
