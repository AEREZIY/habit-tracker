"""Чистая логика трекера: поиск привычек и подсчёт серий."""

from datetime import date, timedelta


def find_habit(habits, name):
    """Найти привычку по названию без учёта регистра."""
    key = name.casefold()
    for habit in habits:
        if habit["name"].casefold() == key:
            return habit
    return None


def current_streak(habit, today=None):
    """Текущая серия: дни подряд до сегодня.

    Если сегодня ещё не отмечено, но вчера отмечено, серия считается
    по вчерашний день и остаётся «живой».
    """
    today = today or date.today()
    done = _done_days(habit)
    day = today if today in done else today - timedelta(days=1)
    count = 0
    while day in done:
        count += 1
        day -= timedelta(days=1)
    return count


def best_streak(habit):
    """Лучшая серия: самая длинная цепочка дней подряд за всё время."""
    days = sorted(_done_days(habit))
    best = run = 0
    prev = None
    for day in days:
        run = run + 1 if prev is not None and (day - prev).days == 1 else 1
        best = max(best, run)
        prev = day
    return best


def _done_days(habit):
    return {date.fromisoformat(day) for day in habit["done"]}
