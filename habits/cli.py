"""Командная строка трекера привычек."""

import argparse
import sys
from datetime import date

from . import __version__
from .core import best_streak, current_streak
from .service import TrackerError, add_habit, remove_habit, require_habit, set_done
from .storage import StorageError, default_path, load, save


def _join_name(parts):
    return " ".join(parts).strip()


def _parse_day(value):
    if value is None:
        return date.today()
    try:
        return date.fromisoformat(value)
    except ValueError:
        sys.exit(f"Неверная дата: {value!r}. Ожидается формат ГГГГ-ММ-ДД.")


def req_habit(data, name):
    try:
        return require_habit(data, name)
    except TrackerError as exc:
        sys.exit(str(exc))


def cmd_add(data, path, args):
    try:
        name = add_habit(data, _join_name(args.name))
    except TrackerError as exc:
        sys.exit(str(exc))
    save(path, data)
    print(f"Добавлено: {name}")


def cmd_list(data, path, args):
    habits = data["habits"]
    if not habits:
        print("Привычек пока нет. Добавьте первую: habits add <название>")
        return
    today = date.today()
    key = today.isoformat()
    width = max(len(h["name"]) for h in habits)
    for habit in habits:
        mark = "x" if key in habit["done"] else " "
        print(
            f"[{mark}] {habit['name']:<{width}}  "
            f"серия: {current_streak(habit, today)}  "
            f"лучшая: {best_streak(habit)}"
        )


def cmd_done(data, path, args):
    name = _join_name(args.name)
    req_habit(data, name)
    day = _parse_day(args.date)
    iso = day.isoformat()
    if day > date.today():
        sys.exit(f"Дата {iso} в будущем — отметить её нельзя.")
    habit, changed = set_done(data, name, day, True)
    if not changed:
        print(f"Уже отмечено: {habit['name']} за {iso}")
        return
    save(path, data)
    print(f"Отмечено: {habit['name']} за {iso}. Серия: {current_streak(habit)}")


def cmd_undo(data, path, args):
    name = _join_name(args.name)
    req_habit(data, name)
    day = _parse_day(args.date)
    iso = day.isoformat()
    habit, changed = set_done(data, name, day, False)
    if not changed:
        print(f"Отметки нет: {habit['name']} за {iso}")
        return
    save(path, data)
    print(f"Отметка снята: {habit['name']} за {iso}. Серия: {current_streak(habit)}")


def cmd_remove(data, path, args):
    try:
        habit = remove_habit(data, _join_name(args.name))
    except TrackerError as exc:
        sys.exit(str(exc))
    save(path, data)
    print(f"Удалено: {habit['name']}")


def cmd_gui(data, path, args):
    try:
        from .gui import run
    except ImportError:
        sys.exit("Tkinter недоступен. Установите Tk (например, пакет python3-tk).")
    run(path)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="habits", description="Консольный трекер привычек."
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="добавить привычку")
    p.add_argument("name", nargs="+", help="название привычки")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="показать привычки, текущую и лучшую серии")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("done", help="отметить выполнение")
    p.add_argument("name", nargs="+", help="название привычки")
    p.add_argument("--date", help="дата в формате ГГГГ-ММ-ДД (по умолчанию сегодня)")
    p.set_defaults(func=cmd_done)

    p = sub.add_parser("undo", help="снять отметку")
    p.add_argument("name", nargs="+", help="название привычки")
    p.add_argument("--date", help="дата в формате ГГГГ-ММ-ДД (по умолчанию сегодня)")
    p.set_defaults(func=cmd_undo)

    p = sub.add_parser("remove", help="удалить привычку")
    p.add_argument("name", nargs="+", help="название привычки")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("gui", help="открыть графический интерфейс (tkinter)")
    p.set_defaults(func=cmd_gui)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    path = default_path()
    try:
        data = load(path)
        args.func(data, path, args)
    except StorageError as exc:
        sys.exit(str(exc))
