"""Графический интерфейс трекера на tkinter (стандартная библиотека)."""

import tkinter as tk
from datetime import date, timedelta
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from .core import best_streak, current_streak, find_habit
from .service import TrackerError, add_habit, remove_habit, set_done
from .storage import StorageError, load, save

WEEKDAY_SHORT = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")
WEEK_LENGTH = 7

COLORS = {
    "bg": "#f4f5f7",
    "card": "#ffffff",
    "border": "#dfe3e8",
    "text": "#1f2933",
    "muted": "#7b8794",
    "accent": "#2f855a",
    "accent_dark": "#276749",
    "day_off": "#e9edf1",
    "day_off_active": "#d7dde4",
    "checkbox_border": "#b8c2cc",
    "danger": "#c53030",
    "danger_bg": "#fde8e8",
}


class CheckToggle(tk.Canvas):
    SIZE = 24

    def __init__(self, parent, done, command, family):
        super().__init__(
            parent,
            width=self.SIZE,
            height=self.SIZE,
            bg=COLORS["card"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.done = done
        self.command = command
        self._font = tkfont.Font(family=family, size=10, weight="bold")
        self.bind("<Button-1>", lambda _event: self.command())
        self._draw()

    def _draw(self):
        self.delete("all")
        box = (2, 2, self.SIZE - 2, self.SIZE - 2)
        if self.done:
            self.create_oval(*box, fill=COLORS["accent"], outline=COLORS["accent"])
            self.create_text(
                self.SIZE // 2,
                self.SIZE // 2,
                text="✓",
                fill="#ffffff",
                font=self._font,
            )
        else:
            self.create_oval(
                *box, fill="#ffffff", outline=COLORS["checkbox_border"], width=2
            )


class HabitsApp:
    def __init__(self, root, path):
        self.root = root
        self.path = path
        self.data = load(path)
        self.family = ""
        self._setup_window()
        self._setup_style()
        self._build_layout()
        self._refresh()

    def _setup_window(self):
        self.root.title("habits — трекер привычек")
        self.root.configure(bg=COLORS["bg"])
        self.root.minsize(620, 420)
        width, height = 780, 660
        x = (self.root.winfo_screenwidth() - width) // 2
        y = max((self.root.winfo_screenheight() - height) // 3, 0)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _setup_style(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        self.family = tkfont.nametofont("TkDefaultFont").actual("family")
        family = self.family

        style.configure("App.TFrame", background=COLORS["bg"])
        style.configure("Card.TFrame", background=COLORS["card"])
        style.configure(
            "Title.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["text"],
            font=(family, 20, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["muted"],
            font=(family, 10),
        )
        style.configure(
            "Empty.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["muted"],
            font=(family, 12),
        )
        style.configure(
            "Name.TLabel",
            background=COLORS["card"],
            foreground=COLORS["text"],
            font=(family, 12, "bold"),
        )
        style.configure(
            "Streak.TLabel",
            background=COLORS["card"],
            foreground=COLORS["muted"],
            font=(family, 10),
        )
        style.configure(
            "Done.TLabel",
            background=COLORS["card"],
            foreground=COLORS["accent_dark"],
            font=(family, 10, "bold"),
        )
        style.configure(
            "Add.TEntry",
            fieldbackground="#ffffff",
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            lightcolor=COLORS["border"],
            darkcolor=COLORS["border"],
            padding=6,
        )
        style.map(
            "Add.TEntry",
            bordercolor=[("focus", COLORS["accent"])],
            lightcolor=[("focus", COLORS["accent"])],
            darkcolor=[("focus", COLORS["accent"])],
        )
        style.configure(
            "Accent.TButton",
            background=COLORS["accent"],
            foreground="#ffffff",
            borderwidth=0,
            padding=(18, 8),
            font=(family, 10, "bold"),
        )
        style.map(
            "Accent.TButton",
            background=[
                ("active", COLORS["accent_dark"]),
                ("pressed", COLORS["accent_dark"]),
            ],
            foreground=[("active", "#ffffff"), ("pressed", "#ffffff")],
        )
        style.configure(
            "Danger.TButton",
            background=COLORS["card"],
            foreground=COLORS["danger"],
            borderwidth=0,
            padding=(8, 2),
            font=(family, 9),
        )
        style.map(
            "Danger.TButton",
            background=[
                ("active", COLORS["danger_bg"]),
                ("pressed", COLORS["danger_bg"]),
            ],
            foreground=[("active", COLORS["danger"])],
        )
        style.configure(
            "DayOn.TButton",
            background=COLORS["accent"],
            foreground="#ffffff",
            borderwidth=0,
            padding=(7, 4),
            font=(family, 9, "bold"),
        )
        style.map(
            "DayOn.TButton",
            background=[
                ("active", COLORS["accent_dark"]),
                ("pressed", COLORS["accent_dark"]),
            ],
            foreground=[("active", "#ffffff"), ("pressed", "#ffffff")],
        )
        style.configure(
            "DayOff.TButton",
            background=COLORS["day_off"],
            foreground=COLORS["muted"],
            borderwidth=0,
            padding=(7, 4),
            font=(family, 9),
        )
        style.map(
            "DayOff.TButton",
            background=[
                ("active", COLORS["day_off_active"]),
                ("pressed", COLORS["day_off_active"]),
            ],
        )

    def _build_layout(self):
        header = ttk.Frame(self.root, style="App.TFrame", padding=(28, 22, 28, 6))
        header.pack(fill="x")
        ttk.Label(header, text="Мои привычки", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Отмечайте выполнение — текущая и лучшая серии считаются автоматически.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        form = ttk.Frame(self.root, style="App.TFrame", padding=(28, 12, 28, 12))
        form.pack(fill="x")
        self.entry = ttk.Entry(form, style="Add.TEntry", font=(self.family, 11))
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", self._add)
        ttk.Button(
            form, text="Добавить", style="Accent.TButton", command=self._add
        ).pack(side="left", padx=(10, 0))

        footer = ttk.Frame(self.root, style="App.TFrame", padding=(28, 8, 28, 14))
        footer.pack(side="bottom", fill="x")
        ttk.Label(
            footer, text=f"Данные: {self.path}", style="Subtitle.TLabel"
        ).pack(anchor="w")

        body = ttk.Frame(self.root, style="App.TFrame", padding=(28, 0, 28, 0))
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, bg=COLORS["bg"], highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.list_frame = ttk.Frame(self.canvas, style="App.TFrame")
        self._canvas_window = self.canvas.create_window(
            (0, 0), window=self.list_frame, anchor="nw"
        )
        self.list_frame.bind(
            "<Configure>",
            lambda _event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            ),
        )
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self._canvas_window, width=event.width
            ),
        )
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", self._on_mousewheel)
        self.root.bind_all("<Button-5>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        if getattr(event, "num", None) == 4:
            delta = -1
        elif getattr(event, "num", None) == 5:
            delta = 1
        else:
            delta = -int(event.delta / 120)
        if delta:
            self.canvas.yview_scroll(delta, "units")

    def _build_card(self, habit, today):
        name = habit["name"]
        today_iso = today.isoformat()
        done_set = set(habit["done"])

        border = tk.Frame(self.list_frame, bg=COLORS["border"])
        border.pack(fill="x", pady=(0, 10))
        card = ttk.Frame(border, style="Card.TFrame", padding=(16, 12, 12, 12))
        card.pack(fill="x", padx=1, pady=1)

        top = ttk.Frame(card, style="Card.TFrame")
        top.pack(fill="x")

        CheckToggle(
            top,
            done=today_iso in done_set,
            family=self.family,
            command=lambda n=name: self._toggle_day(n, date.today().isoformat()),
        ).pack(side="left")

        ttk.Label(top, text=name, style="Name.TLabel").pack(side="left", padx=(8, 0))

        ttk.Button(
            top,
            text="Удалить",
            style="Danger.TButton",
            command=lambda n=name: self._remove(n),
        ).pack(side="right")

        current = current_streak(habit, today)
        best = best_streak(habit)
        ttk.Label(top, text=f"· лучшая {best}", style="Streak.TLabel").pack(
            side="right", padx=(6, 12)
        )
        ttk.Label(
            top,
            text=f"серия {current}",
            style="Done.TLabel" if current > 0 else "Streak.TLabel",
        ).pack(side="right")

        strip = ttk.Frame(card, style="Card.TFrame")
        strip.pack(fill="x", padx=(26, 0), pady=(10, 0))
        for offset in range(WEEK_LENGTH - 1, -1, -1):
            day = today - timedelta(days=offset)
            iso = day.isoformat()
            is_done = iso in done_set
            ttk.Button(
                strip,
                text=f"{WEEKDAY_SHORT[day.weekday()]}\n{day.day}",
                style="DayOn.TButton" if is_done else "DayOff.TButton",
                command=lambda n=name, d=iso: self._toggle_day(n, d),
            ).pack(side="left", padx=(0, 4))

    def _refresh(self):
        pos = self.canvas.yview()[0]
        for child in self.list_frame.winfo_children():
            child.destroy()
        habits = self.data["habits"]
        today = date.today()
        if habits:
            for habit in habits:
                self._build_card(habit, today)
        else:
            ttk.Label(
                self.list_frame,
                text="Пока нет привычек — добавьте первую в поле выше.",
                style="Empty.TLabel",
            ).pack(pady=60)
        self.list_frame.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.canvas.yview_moveto(pos)

    def _add(self, event=None):
        raw = self.entry.get()
        if not raw.strip():
            self.entry.focus_set()
            return
        try:
            add_habit(self.data, raw)
            save(self.path, self.data)
        except (TrackerError, StorageError) as exc:
            messagebox.showwarning("Не получилось", str(exc), parent=self.root)
            self._reload()
            return
        self.entry.delete(0, tk.END)
        self._refresh()

    def _toggle_day(self, name, iso):
        day = date.fromisoformat(iso)
        if day > date.today():
            self._refresh()
            return
        habit = find_habit(self.data["habits"], name)
        if habit is None:
            self._reload()
            return
        want_done = iso not in habit["done"]
        try:
            set_done(self.data, name, day, want_done)
            save(self.path, self.data)
        except (TrackerError, StorageError) as exc:
            messagebox.showerror("Ошибка", str(exc), parent=self.root)
            self._reload()
            return
        self._refresh()

    def _remove(self, name):
        confirmed = messagebox.askyesno(
            "Удаление",
            f"Удалить привычку «{name}» вместе со всей историей?",
            parent=self.root,
        )
        if not confirmed:
            return
        try:
            remove_habit(self.data, name)
            save(self.path, self.data)
        except (TrackerError, StorageError) as exc:
            messagebox.showerror("Ошибка", str(exc), parent=self.root)
            self._reload()
            return
        self._refresh()

    def _reload(self):
        try:
            self.data = load(self.path)
        except StorageError as exc:
            messagebox.showerror("Ошибка", str(exc), parent=self.root)
        self._refresh()


def _enable_dpi_awareness():
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


def run(path):
    _enable_dpi_awareness()
    root = tk.Tk()
    HabitsApp(root, path)
    root.mainloop()
