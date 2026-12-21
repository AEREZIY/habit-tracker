"""Чтение и запись habits.json."""

import json
import os
from datetime import date
from pathlib import Path

DEFAULT_FILENAME = "habits.json"
ENV_VAR = "HABITS_FILE"


class StorageError(Exception):
    """Ошибка чтения или записи файла с данными."""


def default_path():
    return Path(os.environ.get(ENV_VAR) or DEFAULT_FILENAME)


def load(path):
    if not path.exists():
        return {"habits": []}
    try:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        raise StorageError(f"Не удалось прочитать {path}: {exc}") from exc
    _validate(data, path)
    return data


def save(path, data):
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except OSError as exc:
        tmp.unlink(missing_ok=True)
        raise StorageError(f"Не удалось сохранить {path}: {exc}") from exc


def _validate(data, path):
    if not isinstance(data, dict) or not isinstance(data.get("habits"), list):
        raise StorageError(f"Файл {path} повреждён: ожидается объект с полем 'habits'.")
    for habit in data["habits"]:
        if (
            not isinstance(habit, dict)
            or not isinstance(habit.get("name"), str)
            or not habit["name"].strip()
            or not isinstance(habit.get("done"), list)
        ):
            raise StorageError(f"Файл {path} повреждён: некорректная запись привычки.")
        for day in habit["done"]:
            if not isinstance(day, str):
                raise StorageError(f"Файл {path} повреждён: дата должна быть строкой.")
            try:
                date.fromisoformat(day)
            except ValueError as exc:
                raise StorageError(
                    f"Файл {path} повреждён: неверная дата {day!r}."
                ) from exc
