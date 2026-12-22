"""Синтаксический анализ методом рекурсивного спуска."""

from dataclasses import dataclass
from decimal import Decimal

from lexer import Token


@dataclass
class Comparison:
    column: str
    op: str
    value: str | Decimal


@dataclass
class Logic:
    op: str
    left: "Condition"
    right: "Condition"


type Condition = Comparison | Logic


@dataclass
class Query:
    columns: list[str] | None  # None означает SELECT *
    table: str
    where: Condition | None
    order: list[tuple[str, bool]]  # имя столбца и признак DESC


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.i = 0

    def accept(self, kind: str) -> bool:
        if self.tokens[self.i].kind != kind:
            return False
        self.i += 1
        return True

    def expect(self, kind: str) -> str:
        token = self.tokens[self.i]
        if not self.accept(kind):
            names = {"NAME": "имя", "OP": "оператор сравнения", "EOF": "конец запроса"}
            raise ValueError(
                f"Синтаксическая ошибка на позиции {token.pos}: "
                f"ожидалось {names.get(kind, kind)}, получено {token.value or 'конец запроса'}"
            )
        return token.value

    def parse(self) -> Query:
        self.expect("SELECT")
        columns = None
        if not self.accept("*"):
            columns = [self.expect("NAME")]
            while self.accept(","):
                columns.append(self.expect("NAME"))
        self.expect("FROM")
        table = self.expect("NAME")
        where = self.parse_or() if self.accept("WHERE") else None
        order = []
        if self.accept("ORDER"):
            self.expect("BY")
            while True:
                column = self.expect("NAME")
                descending = self.accept("DESC")
                if not descending:
                    self.accept("ASC")
                order.append((column, descending))
                if not self.accept(","):
                    break
        self.accept(";")
        self.expect("EOF")
        return Query(columns, table, where, order)

    # AND связывает условия сильнее, чем OR.
    def parse_or(self) -> Condition:
        left = self.parse_and()
        while self.accept("OR"):
            left = Logic("OR", left, self.parse_and())
        return left

    def parse_and(self) -> Condition:
        left = self.parse_atom()
        while self.accept("AND"):
            left = Logic("AND", left, self.parse_atom())
        return left

    def parse_atom(self) -> Condition:
        if self.accept("("):
            condition = self.parse_or()
            self.expect(")")
            return condition
        column = self.expect("NAME")
        op = self.expect("OP")
        token = self.tokens[self.i]
        if self.accept("NUMBER"):
            return Comparison(column, op, Decimal(token.value))
        if self.accept("STRING"):
            return Comparison(column, op, token.value)
        raise ValueError(
            f"Синтаксическая ошибка на позиции {token.pos}: ожидалось число или строка"
        )
