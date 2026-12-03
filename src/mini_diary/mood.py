"""Словарный анализ настроения русскоязычной записи."""

import re

POSITIVE_WORDS = frozenset(
    [
        "рад",
        "рада",
        "рады",
        "радость",
        "счастье",
        "счастлив",
        "счастлива",
        "хорошо",
        "прекрасный",
        "отлично",
        "доволен",
        "довольна",
        "весело",
        "улыбка",
        "нравится",
    ]
)
NEGATIVE_WORDS = frozenset(
    [
        "грустно",
        "грусть",
        "печаль",
        "печально",
        "плохо",
        "устал",
        "устала",
        "тревога",
        "обидно",
        "расстроен",
        "расстроена",
        "злость",
    ]
)


def analyze_mood(text: str) -> str:
    """Суммирует оценки слов. Частица «не» меняет знак следующего слова."""
    score = 0
    previous = ""
    for word in re.findall(r"\w+|[^\w\s]", text.casefold()):
        weight = 0
        if word in POSITIVE_WORDS:
            weight = 1
        elif word in NEGATIVE_WORDS:
            weight = -1
        score += -weight if previous == "не" else weight
        previous = word
    if score > 0:
        return "положительное"
    if score < 0:
        return "отрицательное"
    return "нейтральное"
