import unittest
from datetime import date

from habits.service import (
    TrackerError,
    add_habit,
    remove_habit,
    require_habit,
    set_done,
)


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.data = {"habits": []}

    def test_add_trims_name(self):
        self.assertEqual(add_habit(self.data, "  Читать  "), "Читать")
        self.assertEqual(self.data["habits"], [{"name": "Читать", "done": []}])

    def test_add_rejects_blank(self):
        with self.assertRaises(TrackerError):
            add_habit(self.data, "   ")

    def test_add_rejects_duplicate_case_insensitive(self):
        add_habit(self.data, "Drink Water")
        with self.assertRaises(TrackerError):
            add_habit(self.data, "drink water")

    def test_set_done_marks_and_sorts(self):
        add_habit(self.data, "Читать")
        _, changed = set_done(self.data, "Читать", date(2026, 1, 2), True)
        self.assertTrue(changed)
        set_done(self.data, "Читать", date(2026, 1, 1), True)
        self.assertEqual(
            self.data["habits"][0]["done"], ["2026-01-01", "2026-01-02"]
        )

    def test_set_done_is_idempotent(self):
        add_habit(self.data, "Читать")
        set_done(self.data, "Читать", date(2026, 1, 1), True)
        _, changed = set_done(self.data, "Читать", date(2026, 1, 1), True)
        self.assertFalse(changed)
        self.assertEqual(len(self.data["habits"][0]["done"]), 1)

    def test_set_done_false_removes_mark(self):
        add_habit(self.data, "Читать")
        set_done(self.data, "Читать", date(2026, 1, 1), True)
        _, changed = set_done(self.data, "Читать", date(2026, 1, 1), False)
        self.assertTrue(changed)
        self.assertEqual(self.data["habits"][0]["done"], [])

    def test_set_done_false_without_mark(self):
        add_habit(self.data, "Читать")
        _, changed = set_done(self.data, "Читать", date(2026, 1, 1), False)
        self.assertFalse(changed)

    def test_operations_on_unknown_habit(self):
        with self.assertRaises(TrackerError):
            require_habit(self.data, "нет")
        with self.assertRaises(TrackerError):
            set_done(self.data, "нет", date(2026, 1, 1), True)
        with self.assertRaises(TrackerError):
            remove_habit(self.data, "нет")

    def test_remove_habit(self):
        add_habit(self.data, "Читать")
        habit = remove_habit(self.data, "читать")
        self.assertEqual(habit["name"], "Читать")
        self.assertEqual(self.data["habits"], [])
