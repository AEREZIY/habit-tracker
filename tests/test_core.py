import unittest
from datetime import date

from habits.core import best_streak, current_streak, find_habit


def habit(*days):
    return {"name": "test", "done": [day.isoformat() for day in days]}


class CurrentStreakTests(unittest.TestCase):
    TODAY = date(2026, 12, 21)

    def test_empty_is_zero(self):
        self.assertEqual(current_streak(habit(), self.TODAY), 0)

    def test_counts_run_ending_today(self):
        h = habit(date(2026, 12, 19), date(2026, 12, 20), date(2026, 12, 21))
        self.assertEqual(current_streak(h, self.TODAY), 3)

    def test_run_ending_yesterday_stays_alive(self):
        h = habit(date(2026, 12, 19), date(2026, 12, 20))
        self.assertEqual(current_streak(h, self.TODAY), 2)

    def test_gap_breaks_streak(self):
        h = habit(date(2026, 12, 21), date(2026, 12, 19))
        self.assertEqual(current_streak(h, self.TODAY), 1)

    def test_old_marks_only_is_zero(self):
        h = habit(date(2026, 12, 18), date(2026, 12, 19))
        self.assertEqual(current_streak(h, self.TODAY), 0)

    def test_future_marks_do_not_count(self):
        h = habit(date(2026, 12, 22), date(2026, 12, 23))
        self.assertEqual(current_streak(h, self.TODAY), 0)

    def test_year_boundary(self):
        today = date(2026, 1, 1)
        h = habit(date(2025, 12, 30), date(2025, 12, 31), date(2026, 1, 1))
        self.assertEqual(current_streak(h, today), 3)


class BestStreakTests(unittest.TestCase):
    def test_empty_is_zero(self):
        self.assertEqual(best_streak(habit()), 0)

    def test_single_day(self):
        self.assertEqual(best_streak(habit(date(2026, 1, 1))), 1)

    def test_longest_run_in_middle(self):
        days = [date(2026, 1, d) for d in (1, 2, 4, 5, 6, 7, 10, 11)]
        self.assertEqual(best_streak(habit(*days)), 4)

    def test_unsorted_input(self):
        h = habit(date(2026, 1, 5), date(2026, 1, 1), date(2026, 1, 2))
        self.assertEqual(best_streak(h), 2)

    def test_duplicates_do_not_inflate(self):
        h = {"name": "test", "done": ["2026-01-01", "2026-01-01", "2026-01-02"]}
        self.assertEqual(best_streak(h), 2)

    def test_year_boundary(self):
        h = habit(date(2025, 12, 30), date(2025, 12, 31), date(2026, 1, 1))
        self.assertEqual(best_streak(h), 3)

    def test_best_survives_broken_current(self):
        h = habit(
            date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3),
            date(2026, 1, 10),
        )
        self.assertEqual(current_streak(h, date(2026, 1, 10)), 1)
        self.assertEqual(best_streak(h), 3)


class FindHabitTests(unittest.TestCase):
    def test_case_insensitive(self):
        h = {"name": "Drink Water", "done": []}
        self.assertIs(find_habit([h], "drink water"), h)

    def test_missing(self):
        self.assertIsNone(find_habit([], "nope"))
