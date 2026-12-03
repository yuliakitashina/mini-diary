"""Показывает пять команд мини-дневника на отдельной временной базе."""

import subprocess
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    day = "2026-11-29"
    commands = [
        ["add", day, "Я рада, что сдала лабораторную.", "--tags", "Учёба", "Python"],
        ["find", day],
        ["mood", "1"],
        ["tags"],
        ["delete", "1"],
        ["find", day],
    ]

    with TemporaryDirectory() as demo_dir:
        for arguments in commands:
            print(f"\nКоманда {arguments[0]}", flush=True)
            subprocess.run(["mini-diary", *arguments], cwd=demo_dir, check=True)
