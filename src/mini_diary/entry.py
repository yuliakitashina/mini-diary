"""Запись дневника и её сохранённая версия с постоянным номером."""

from datetime import date


def require_entry_number(number: int) -> None:
    """Проверяет точный тип и положительность номера записи."""
    if type(number) is not int or number < 1:
        raise ValueError("Номер записи должен быть положительным целым числом.")


def parse_date(value: str) -> date:
    """Разбирает календарную дату в формате ГГГГ-ММ-ДД."""
    try:
        day = date.fromisoformat(value)
    except ValueError:
        raise ValueError("Укажите существующую дату в формате ГГГГ-ММ-ДД.") from None
    if day.isoformat() != value:
        raise ValueError("Укажите дату в формате ГГГГ-ММ-ДД.")
    return day


class Entry:
    """Хранит дату, текст и уникальные метки одной записи."""

    def __init__(self, day: date, text: str, tags: tuple[str, ...] = ()) -> None:
        """Проверяет данные и приводит метки к общему регистру."""
        if type(day) is not date:
            raise ValueError("Для записи нужна календарная дата.")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Текст записи должен содержать хотя бы один символ.")
        clean_tags: list[str] = []
        for tag in tags:
            if not isinstance(tag, str) or not tag.strip():
                raise ValueError("Метка должна содержать хотя бы один символ.")
            name = tag.strip().casefold()
            if name not in clean_tags:
                clean_tags.append(name)
        self.__day = day
        self.__text = text.strip()
        self.__tags = tuple(clean_tags)

    @property
    def day(self) -> date:
        """Возвращает дату записи."""
        return self.__day

    @property
    def text(self) -> str:
        """Возвращает текст записи."""
        return self.__text

    @property
    def tags(self) -> tuple[str, ...]:
        """Возвращает метки в порядке их первого появления."""
        return self.__tags


class SavedEntry(Entry):
    """Сохранённая запись с номером для просмотра и удаления."""

    def __init__(
        self, number: int, day: date, text: str, tags: tuple[str, ...] = ()
    ) -> None:
        """Создаёт запись и связывает её с выданным дневником номером."""
        super().__init__(day, text, tags)
        require_entry_number(number)
        self.__number = number

    @property
    def number(self) -> int:
        """Возвращает постоянный номер записи."""
        return self.__number

    def __str__(self) -> str:
        """Формирует строку для просмотра найденной записи."""
        line = f"#{self.number} | {self.day.isoformat()} | {self.text}"
        if self.tags:
            line += " | " + ", ".join(self.tags)
        return line
