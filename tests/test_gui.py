import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

try:
    import tkinter as tk

    from habits.gui import HabitsApp
except ImportError:  # tkinter отсутствует (например, нет python3-tk)
    tk = None


def widget_texts(widget):
    texts = []
    for child in widget.winfo_children():
        try:
            texts.append(str(child.cget("text")))
        except tk.TclError:
            pass
        texts.extend(widget_texts(child))
    return texts


@unittest.skipIf(tk is None, "tkinter недоступен")
class GuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"нет графического окружения: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp_dir = Path(tmp.name)
        self.path = self.tmp_dir / "habits.json"
        self.app = HabitsApp(self.root, self.path)

    def read_habits(self):
        return json.loads(self.path.read_text(encoding="utf-8"))["habits"]

    def add_via_entry(self, name):
        self.app.entry.insert(0, name)
        self.app._add()

    def test_add_creates_habit_and_card(self):
        self.add_via_entry("Читать")
        self.assertEqual(self.read_habits(), [{"name": "Читать", "done": []}])
        self.assertEqual(len(self.app.list_frame.winfo_children()), 1)
        self.assertEqual(self.app.entry.get(), "")

    def test_blank_add_is_ignored(self):
        self.app.entry.insert(0, "   ")
        self.app._add()
        self.assertFalse(self.path.exists())

    def test_duplicate_add_shows_warning(self):
        self.add_via_entry("Читать")
        self.app.entry.insert(0, "читать")
        with mock.patch("habits.gui.messagebox.showwarning") as warn:
            self.app._add()
        warn.assert_called_once()
        self.assertEqual(len(self.read_habits()), 1)

    def test_toggle_today_marks_and_unmarks(self):
        self.add_via_entry("Читать")
        today_iso = date.today().isoformat()
        self.app._toggle_day("Читать", today_iso)
        self.assertEqual(self.read_habits()[0]["done"], [today_iso])
        self.app._toggle_day("Читать", today_iso)
        self.assertEqual(self.read_habits()[0]["done"], [])

    def test_toggle_past_day_backfills(self):
        self.add_via_entry("Читать")
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        self.app._toggle_day("Читать", yesterday)
        self.assertIn(yesterday, self.read_habits()[0]["done"])

    def test_remove_after_confirmation(self):
        self.add_via_entry("Читать")
        with mock.patch("habits.gui.messagebox.askyesno", return_value=True):
            self.app._remove("Читать")
        self.assertEqual(self.read_habits(), [])
        children = self.app.list_frame.winfo_children()
        self.assertEqual(len(children), 1)
        self.assertIn("Пока нет привычек", children[0].cget("text"))

    def test_remove_cancelled_keeps_habit(self):
        self.add_via_entry("Читать")
        with mock.patch("habits.gui.messagebox.askyesno", return_value=False):
            self.app._remove("Читать")
        self.assertEqual(len(self.read_habits()), 1)

    def test_shows_current_and_best_streaks(self):
        path = self.tmp_dir / "seeded.json"
        today = date.today()
        # серия 4 дня (с перерывом), затем текущая серия 3 дня
        done = [
            (today - timedelta(days=offset)).isoformat()
            for offset in (10, 9, 8, 7, 2, 1, 0)
        ]
        path.write_text(
            json.dumps({"habits": [{"name": "Бегать", "done": done}]}),
            encoding="utf-8",
        )
        self.app = HabitsApp(self.root, path)
        texts = widget_texts(self.app.list_frame)
        self.assertIn("Бегать", texts)
        self.assertIn("серия 3", texts)
        self.assertIn("· лучшая 4", texts)

    def test_week_strip_marks_done_days(self):
        self.add_via_entry("Читать")
        yesterday = date.today() - timedelta(days=1)
        self.app._toggle_day("Читать", yesterday.isoformat())
        styles = []

        def collect_buttons(widget):
            for child in widget.winfo_children():
                try:
                    style = str(child.cget("style"))
                except tk.TclError:
                    style = ""
                if style.startswith("Day"):
                    styles.append(style)
                collect_buttons(child)

        collect_buttons(self.app.list_frame)
        self.assertEqual(len(styles), 7)
        self.assertEqual(styles.count("DayOn.TButton"), 1)
        self.assertEqual(styles.count("DayOff.TButton"), 6)


if __name__ == "__main__":
    unittest.main()
