import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from main import main


class InterpreterTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        (self.folder / "люди.csv").write_text(
            'id;имя;балл\n1;Аня;10\n2;Иван;2\n3;Олег;\n4;"Яна; И.";2\n',
            encoding="utf-8-sig",
        )

    def query(self, sql: str) -> list[str]:
        (self.folder / "input.txt").write_text(sql, encoding="utf-8")
        main(self.folder)
        return (self.folder / "output.txt").read_text(encoding="utf-8").splitlines()

    def test_editor_query(self) -> None:
        for sql, expected in [
            ("SELECT x FROM люди", False),
            ("SELECT * FROM люди", True),
        ]:
            ok, message = main(self.folder, sql)
            self.assertEqual(ok, expected)
            self.assertEqual(
                (self.folder / "input.txt").read_text(encoding="utf-8"), sql
            )
            self.assertEqual(
                (self.folder / "output.txt").read_text(encoding="utf-8"), message + "\n"
            )

    def test_sort(self) -> None:
        result = self.query("select ID from Люди order by балл asc, id desc;")
        self.assertEqual(result[2:], ["4", "2", "1", "3"])

    def test_logic(self) -> None:
        sql = "SELECT id FROM люди WHERE "
        self.assertEqual(
            self.query(sql + "id = 1 OR id = 2 AND балл < 5")[2:], ["1", "2"]
        )
        self.assertEqual(self.query(sql + "(id = 1 OR id = 2) AND балл < 5")[2:], ["2"])
        self.assertEqual(self.query(sql + "имя = 'Яна; И.'")[2:], ["4"])
        self.assertEqual(self.query(sql + "балл <> 2")[2:], ["1"])

    def test_empty(self) -> None:
        self.assertEqual(
            self.query("SELECT * FROM люди WHERE id > 10"),
            ["id | имя | балл", "---+-----+-----"],
        )

    def test_errors(self) -> None:
        for sql, error in [
            ("SELECT @ FROM люди", "Лексическая"),
            ("SELECT имя FORM люди", "Синтаксическая"),
            ("SELECT * FROM люди WHERE", "Синтаксическая"),
            ("SELECT * FROM люди; SELECT * FROM люди", "Синтаксическая"),
            ("SELECT * FROM нет", "Семантическая"),
            ("SELECT abc FROM люди", "Семантическая"),
            ("SELECT * FROM люди WHERE имя = 1", "Семантическая"),
            ("SELECT * FROM люди ORDER BY xyz", "Семантическая"),
        ]:
            with self.subTest(sql=sql):
                self.assertTrue(self.query(sql)[0].startswith(error))

    def test_csv(self) -> None:
        path = self.folder / "test.csv"
        path.write_text("a,b\n1\n", encoding="utf-8")
        self.assertIn("Ошибка CSV", self.query("SELECT * FROM test")[0])
        path.write_text("a,b\n-5.3,O'Brien\n2.5,B\n", encoding="utf-8")
        sql = "SELECT a FROM test WHERE a <= -5 AND b = 'O''Brien'"
        self.assertEqual(self.query(sql)[2:], ["-5.3"])
