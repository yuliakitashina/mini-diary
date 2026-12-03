"""Проверки модели записи, хранилища, настроения и команд дневника."""

import sqlite3
import sys
from contextlib import closing
from datetime import date
from pathlib import Path

import pytest
from mini_diary.diary import Diary, run_cli
from mini_diary.entry import Entry, SavedEntry, parse_date
from mini_diary.mood import analyze_mood


@pytest.mark.parametrize("value", ["2026-02-29", "20261129", "2026-11-9", "вчера"])
def test_invalid_date(value: str) -> None:
    with pytest.raises(ValueError, match="дату"):
        parse_date(value)


def test_valid_leap_day() -> None:
    assert parse_date("2024-02-29") == date(2024, 2, 29)


def test_entry_tags() -> None:
    entry = Entry(date.today(), "  Запись  ", (" Дом ", "дом", "семья"))
    assert entry.text == "Запись"
    assert entry.tags == ("дом", "семья")


@pytest.mark.parametrize("text,tags", [(" ", ()), ("запись", ("  ",))])
def test_empty_fields(text: str, tags: tuple[str, ...]) -> None:
    with pytest.raises(ValueError):
        Entry(date.today(), text, tags)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Я РАДА. Всё отлично!", "положительное"),
        ("Я устала и мне грустно.", "отрицательное"),
        ("Сегодня понедельник.", "нейтральное"),
        ("Сначала грусть, потом радость.", "нейтральное"),
        ("Мне не грустно.", "положительное"),
        ("Мне не нравится.", "отрицательное"),
        ("Не. Радость!", "положительное"),
    ],
)
def test_mood(text: str, expected: str) -> None:
    assert analyze_mood(text) == expected


def test_diary_across_connections(tmp_path: Path) -> None:
    database = tmp_path / "мой дневник.sqlite3"
    day = date(2026, 11, 29)
    with closing(sqlite3.connect(database)) as connection:
        diary = Diary(connection)
        first = diary.add(Entry(day, "утро", ("сон",)))
        second = diary.add(Entry(day, "вечер", ("сон", "дом")))
        other = diary.add(Entry(date(2026, 11, 30), "завтра", ("планы",)))
    with closing(sqlite3.connect(database)) as connection:
        diary = Diary(connection)
        found = diary.find(day)
        assert [entry.number for entry in found] == [first, second]
        assert all(isinstance(entry, SavedEntry) for entry in found)
        assert isinstance(diary.get(first), Entry)
        assert diary.tags() == ["дом", "планы", "сон"]
        diary.delete(other)
        assert diary.tags() == ["дом", "сон"]
        assert diary.add(Entry(day, "снова утро")) > other
        with pytest.raises(ValueError, match="не найдена"):
            diary.delete(other)
        with pytest.raises(ValueError, match="не найдена"):
            diary.get(other)


def test_five_commands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    database = tmp_path / "demo.sqlite3"

    def run(*args: str) -> str:
        monkeypatch.setattr(sys, "argv", ["mini-diary", "--file", str(database), *args])
        run_cli()
        return capsys.readouterr().out

    assert "№1" in run("add", "2026-11-29", "Я рада", "--tags", "Семья")
    assert "#1 | 2026-11-29 | Я рада | семья" in run("find", "2026-11-29")
    assert run("mood", "1").strip() == "Настроение: положительное"
    assert run("tags").strip() == "семья"
    assert "Удалена запись №1." in run("delete", "1")
    assert run("find", "2026-11-29").strip() == "За эту дату записей нет."
    assert run("tags").strip() == "Меток пока нет."
    with pytest.raises(SystemExit) as error:
        run("mood", "1")
    assert error.value.code == 2
    assert "Запись №1 не найдена" in capsys.readouterr().err


def test_unreadable_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    database = tmp_path / "diary.sqlite3"
    original = b"original non-database file"
    database.write_bytes(original)
    monkeypatch.setattr(sys, "argv", ["mini-diary", "--file", str(database), "tags"])
    with pytest.raises(SystemExit) as error:
        run_cli()
    assert error.value.code == 2
    assert "Ошибка" in capsys.readouterr().err
    assert database.read_bytes() == original


def test_corrupt_tags_are_reported() -> None:
    with closing(sqlite3.connect(":memory:")) as connection:
        diary = Diary(connection)
        number = diary.add(Entry(date.today(), "тест"))
        connection.execute("UPDATE entries SET tags = ?", ('{"bad": 1}',))
        with pytest.raises(ValueError, match="Повреждён список меток"):
            diary.tags()
        with pytest.raises(ValueError, match="Повреждён список меток"):
            diary.get(number)


def test_delete_true_preserves_first_entry() -> None:
    day = date(2026, 11, 30)
    with closing(sqlite3.connect(":memory:")) as connection:
        diary = Diary(connection)
        number = diary.add(Entry(day, "Первая запись"))
        assert number == 1
        with pytest.raises(ValueError, match="положительным целым числом"):
            diary.delete(True)
        assert [entry.number for entry in diary.find(day)] == [number]
        assert diary.get(number).text == "Первая запись"


@pytest.mark.parametrize("number", [True, False, 0, -1, 1.0, "1"])
def test_invalid_number_is_rejected_before_lookup_or_deletion(number: object) -> None:
    day = date(2026, 11, 30)
    with closing(sqlite3.connect(":memory:")) as connection:
        diary = Diary(connection)
        diary.add(Entry(day, "Запись для проверки"))
        for operation in (diary.get, diary.delete):
            with pytest.raises(ValueError, match="положительным целым числом"):
                operation(number)
        assert len(diary.find(day)) == 1
