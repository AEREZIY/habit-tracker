import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from habits.cli import main

try:
    import tkinter  # noqa: F401

    HAS_TK = True
except ImportError:
    HAS_TK = False


class CliTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp_dir = Path(tmp.name)
        self.data_file = self.tmp_dir / "habits.json"
        patcher = mock.patch.dict(os.environ, {"HABITS_FILE": str(self.data_file)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with redirect_stdout(out), redirect_stderr(err):
            try:
                main(list(argv))
            except SystemExit as exc:
                if isinstance(exc.code, int):
                    code = exc.code
                else:
                    code = 1
                    err.write(f"{exc.code}\n")
        return code, out.getvalue(), err.getvalue()

    def ok(self, *argv):
        code, out, err = self.run_cli(*argv)
        self.assertEqual(code, 0, err)
        return out

    def fail(self, *argv):
        code, out, err = self.run_cli(*argv)
        self.assertEqual(code, 1, out + err)
        return err

    @staticmethod
    def day(offset=0):
        return (date.today() + timedelta(days=offset)).isoformat()

    def read_json(self):
        return json.loads(self.data_file.read_text(encoding="utf-8"))

    def write_json(self, content):
        self.data_file.write_text(content, encoding="utf-8")


class AddAndListTests(CliTestCase):
    def test_empty_list_has_hint(self):
        out = self.ok("list")
        self.assertIn("Привычек пока нет", out)

    def test_missing_file_is_treated_as_empty(self):
        self.ok("list")
        self.assertFalse(self.data_file.exists())

    def test_add_and_list(self):
        self.assertIn("Drink water", self.ok("add", "Drink", "water"))
        self.ok("add", "Читать")
        out = self.ok("list")
        self.assertIn("[ ] Drink water", out)
        self.assertIn("серия: 0  лучшая: 0", out)
        self.assertIn("Читать", out)

    def test_add_duplicate_fails(self):
        self.ok("add", "Drink water")
        err = self.fail("add", "drink WATER")
        self.assertIn("уже есть", err)

    def test_add_rejects_blank_name(self):
        err = self.fail("add", "   ")
        self.assertIn("не может быть пустым", err)

    def test_add_persists_to_json(self):
        self.ok("add", "Пить воду")
        self.assertEqual(
            self.read_json(), {"habits": [{"name": "Пить воду", "done": []}]}
        )


class DoneAndUndoTests(CliTestCase):
    def test_done_marks_today_and_shows_in_list(self):
        self.ok("add", "Читать")
        out = self.ok("done", "Читать")
        self.assertIn("Серия: 1", out)
        listing = self.ok("list")
        self.assertIn("[x] Читать", listing)
        self.assertIn("серия: 1  лучшая: 1", listing)

    def test_done_is_idempotent(self):
        self.ok("add", "Читать")
        self.ok("done", "Читать")
        out = self.ok("done", "Читать")
        self.assertIn("Уже отмечено", out)
        self.assertEqual(len(self.read_json()["habits"][0]["done"]), 1)

    def test_backfill_builds_streak(self):
        self.ok("add", "Читать")
        self.ok("done", "Читать", "--date", self.day(-2))
        self.ok("done", "Читать", "--date", self.day(-1))
        out = self.ok("done", "Читать", "--date", self.day(0))
        self.assertIn("Серия: 3", out)
        self.assertIn("серия: 3  лучшая: 3", self.ok("list"))

    def test_best_streak_is_shown_after_break(self):
        self.ok("add", "Читать")
        for offset in (-3, -2, -1, 0):
            self.ok("done", "Читать", "--date", self.day(offset))
        self.ok("undo", "Читать", "--date", self.day(-1))
        self.ok("undo", "Читать", "--date", self.day(0))
        out = self.ok("list")
        self.assertIn("[ ] Читать", out)
        self.assertIn("серия: 0  лучшая: 2", out)

    def test_undo_today(self):
        self.ok("add", "Читать")
        self.ok("done", "Читать")
        out = self.ok("undo", "Читать")
        self.assertIn("Отметка снята", out)
        self.assertIn("серия: 0  лучшая: 0", self.ok("list"))

    def test_undo_missing_mark(self):
        self.ok("add", "Читать")
        out = self.ok("undo", "Читать")
        self.assertIn("Отметки нет", out)

    def test_done_is_case_insensitive(self):
        self.ok("add", "Drink Water")
        self.ok("done", "drink water")
        self.assertIn("[x] Drink Water", self.ok("list"))

    def test_unknown_habit_fails(self):
        err = self.fail("done", "Неведомая")
        self.assertIn("не найдена", err)

    def test_invalid_date_fails(self):
        self.ok("add", "Читать")
        err = self.fail("done", "Читать", "--date", "2026-13-99")
        self.assertIn("Неверная дата", err)

    def test_future_date_fails(self):
        self.ok("add", "Читать")
        err = self.fail("done", "Читать", "--date", self.day(1))
        self.assertIn("в будущем", err)

    def test_dates_are_sorted_in_json(self):
        self.ok("add", "Читать")
        self.ok("done", "Читать", "--date", self.day(-1))
        self.ok("done", "Читать", "--date", self.day(-3))
        self.ok("done", "Читать", "--date", self.day(-2))
        done = self.read_json()["habits"][0]["done"]
        self.assertEqual(done, [self.day(-3), self.day(-2), self.day(-1)])


class RemoveAndStorageTests(CliTestCase):
    def test_remove_habit(self):
        self.ok("add", "Читать")
        self.ok("add", "Бегать")
        out = self.ok("remove", "читать")
        self.assertIn("Удалено: Читать", out)
        listing = self.ok("list")
        self.assertNotIn("Читать", listing)
        self.assertIn("Бегать", listing)

    def test_remove_unknown_fails(self):
        self.fail("remove", "Неведомая")

    def test_corrupted_json_is_not_overwritten(self):
        self.write_json("{oops")
        err = self.fail("list")
        self.assertIn("Не удалось прочитать", err)
        self.assertEqual(self.data_file.read_text(encoding="utf-8"), "{oops")

    def test_invalid_structure_fails(self):
        self.write_json('{"habits": [{"name": "x", "done": ["not-a-date"]}]}')
        err = self.fail("list")
        self.assertIn("повреждён", err)

    def test_version_flag(self):
        code, out, err = self.run_cli("--version")
        self.assertEqual(code, 0, err)
        self.assertTrue(out.startswith("habits "))

    @unittest.skipUnless(HAS_TK, "tkinter недоступен")
    def test_gui_command_delegates_to_gui_module(self):
        with mock.patch("habits.gui.run") as run:
            self.ok("gui")
        run.assert_called_once_with(self.data_file)


if __name__ == "__main__":
    unittest.main()
