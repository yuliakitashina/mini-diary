"""Хранилище записей SQLite и пять команд для работы с дневником."""

import argparse
import json
import sqlite3
from contextlib import closing
from datetime import date

from .entry import Entry, SavedEntry, parse_date, require_entry_number
from .mood import analyze_mood


def read_tags(raw_tags: str) -> tuple[str, ...]:
    """Читает из базы список меток и проверяет его формат."""
    tags = json.loads(raw_tags)
    if not isinstance(tags, list) or any(
        not isinstance(tag, str) or not tag.strip() for tag in tags
    ):
        raise ValueError("Повреждён список меток записи.")
    return tuple(tags)


def restore_entry(row: tuple[int, str, str, str]) -> SavedEntry:
    """Восстанавливает запись из строки таблицы SQLite."""
    number, day, text, raw_tags = row
    return SavedEntry(number, parse_date(day), text, read_tags(raw_tags))


class Diary:
    """Добавляет, ищет и удаляет записи в открытой базе SQLite."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Создаёт таблицу при первом обращении к дневнику."""
        self.__connection = connection
        with self.__connection:
            self.__connection.execute(
                """CREATE TABLE IF NOT EXISTS entries (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       day TEXT NOT NULL,
                       body TEXT NOT NULL,
                       tags TEXT NOT NULL
                   )"""
            )

    def add(self, entry: Entry) -> int:
        """Сохраняет запись и возвращает выданный ей номер."""
        with self.__connection:
            cursor = self.__connection.execute(
                "INSERT INTO entries (day, body, tags) VALUES (?, ?, ?)",
                (
                    entry.day.isoformat(),
                    entry.text,
                    json.dumps(entry.tags, ensure_ascii=False),
                ),
            )
        assert cursor.lastrowid is not None
        return cursor.lastrowid

    def find(self, day: date) -> list[SavedEntry]:
        """Возвращает все записи за указанную дату в порядке добавления."""
        rows = self.__connection.execute(
            "SELECT id, day, body, tags FROM entries WHERE day = ? ORDER BY id",
            (day.isoformat(),),
        )
        return [restore_entry(row) for row in rows]

    def get(self, number: int) -> SavedEntry:
        """Находит конкретную запись по номеру."""
        require_entry_number(number)
        row = self.__connection.execute(
            "SELECT id, day, body, tags FROM entries WHERE id = ?", (number,)
        ).fetchone()
        if row is None:
            raise ValueError(f"Запись №{number} не найдена.")
        return restore_entry(row)

    def delete(self, number: int) -> None:
        """Удаляет запись и сообщает об ошибке, если номер отсутствует."""
        require_entry_number(number)
        with self.__connection:
            cursor = self.__connection.execute(
                "DELETE FROM entries WHERE id = ?", (number,)
            )
            if cursor.rowcount == 0:
                raise ValueError(f"Запись №{number} не найдена.")

    def tags(self) -> list[str]:
        """Собирает уникальные метки оставшихся записей по алфавиту."""
        names: set[str] = set()
        for (raw_tags,) in self.__connection.execute("SELECT tags FROM entries"):
            names.update(read_tags(raw_tags))
        return sorted(names)


def build_parser() -> argparse.ArgumentParser:
    """Описывает команды, их параметры и встроенную справку."""
    parser = argparse.ArgumentParser(description="Личный мини-дневник")
    parser.add_argument("--file", default="diary.sqlite3", help="файл дневника SQLite")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="добавить запись")
    add.add_argument("date", help="дата записи в формате ГГГГ-ММ-ДД")
    add.add_argument("text", help="текст записи")
    add.add_argument("--tags", nargs="+", default=[], help="метки через пробел")
    find = commands.add_parser("find", help="найти записи за указанную дату")
    find.add_argument("date", help="дата в формате ГГГГ-ММ-ДД")
    mood = commands.add_parser("mood", help="оценить настроение записи")
    mood.add_argument("number", type=int, help="номер записи")
    delete = commands.add_parser("delete", help="удалить запись по номеру")
    delete.add_argument("number", type=int, help="номер записи")
    commands.add_parser("tags", help="вывести все используемые метки")
    return parser


def run_cli() -> None:
    """Выполняет одну команду над файлом дневника."""
    parser = build_parser()
    args = parser.parse_args()
    try:
        with closing(sqlite3.connect(args.file)) as connection:
            diary = Diary(connection)
            match args.command:
                case "add":
                    entry = Entry(parse_date(args.date), args.text, tuple(args.tags))
                    print(f"Добавлена запись №{diary.add(entry)}.")
                case "find":
                    entries = diary.find(parse_date(args.date))
                    if not entries:
                        print("За эту дату записей нет.")
                    for entry in entries:
                        print(entry)
                case "mood":
                    print("Настроение:", analyze_mood(diary.get(args.number).text))
                case "delete":
                    diary.delete(args.number)
                    print(f"Удалена запись №{args.number}.")
                case "tags":
                    print(", ".join(diary.tags()) or "Меток пока нет.")
    except (sqlite3.Error, ValueError, OverflowError) as error:
        parser.exit(2, f"Ошибка: {error}\n")


if __name__ == "__main__":
    run_cli()
