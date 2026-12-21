"""Операции над данными трекера, общие для CLI и GUI."""

from .core import find_habit


class TrackerError(Exception):
    """Ошибка операции с привычкой (дубль, пустое имя и т. п.)."""


def add_habit(data, name):
    name = name.strip()
    if not name:
        raise TrackerError("Название привычки не может быть пустым.")
    if find_habit(data["habits"], name):
        raise TrackerError(f"Привычка «{name}» уже есть.")
    data["habits"].append({"name": name, "done": []})
    return name


def require_habit(data, name):
    habit = find_habit(data["habits"], name)
    if habit is None:
        raise TrackerError(f"Привычка «{name}» не найдена.")
    return habit


def set_done(data, name, day, done):
    """Отметить или снять выполнение за день. Возвращает (habit, changed)."""
    habit = require_habit(data, name)
    iso = day.isoformat()
    if done:
        if iso in habit["done"]:
            return habit, False
        habit["done"].append(iso)
        habit["done"].sort()
        return habit, True
    if iso not in habit["done"]:
        return habit, False
    habit["done"].remove(iso)
    return habit, True


def remove_habit(data, name):
    habit = require_habit(data, name)
    data["habits"].remove(habit)
    return habit
