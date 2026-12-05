import calendar
from copy import deepcopy
import shutil
import tkinter as tk
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import filedialog, ttk
from uuid import uuid4
import webbrowser

from PIL import Image, ImageTk

from storage import load_settings, load_tasks, save_settings, save_tasks
from task_manager import TaskManager


def _english_dialog(parent, title, message, labels=("OK",), default="OK"):
    dark = bool(getattr(parent.winfo_toplevel(), "_quadra_dark", False))
    background = "#2B2730" if dark else "#FFFBF5"
    foreground = "#F4EDF1" if dark else "#382C31"
    accent = "#D79AAF" if dark else "#64263B"
    button_bg = "#51404D" if dark else "#EBC6CF"
    secondary_bg = "#39434C" if dark else "#D8E9F2"
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.configure(bg=background)
    result = {"value": labels[0]}
    panel = tk.Frame(dialog, bg=background, padx=22, pady=18)
    panel.pack(fill="both", expand=True)
    tk.Label(panel, text=title, bg=background, fg=accent,
             font=("Times New Roman", 13, "bold")).pack(anchor="w", pady=(0, 8))
    tk.Label(panel, text=message, bg=background, fg=foreground, justify="left",
             wraplength=430, font=("Times New Roman", 10)).pack(anchor="w", fill="x")
    buttons = tk.Frame(panel, bg=background)
    buttons.pack(anchor="e", pady=(18, 0))
    button_refs = {}
    def finish(label):
        result["value"] = label
        dialog.destroy()
    for label in labels:
        button = tk.Button(buttons, text=label, width=10, relief="flat", bd=0,
                           bg=button_bg if label == default else secondary_bg,
                           fg=foreground, activebackground=secondary_bg,
                           font=("Times New Roman", 10, "bold"),
                           command=lambda value=label: finish(value))
        button.pack(side="left", padx=(8, 0))
        button_refs[label] = button
    dialog.protocol("WM_DELETE_WINDOW", lambda: finish("No" if "No" in labels else labels[-1]))
    dialog.bind("<Return>", lambda _event: button_refs[default].invoke())
    dialog.bind("<Escape>", lambda _event: finish("No" if "No" in labels else labels[-1]))
    dialog.grab_set()
    dialog.update_idletasks()
    x = parent.winfo_rootx() + max((parent.winfo_width() - dialog.winfo_width()) // 2, 0)
    y = parent.winfo_rooty() + max((parent.winfo_height() - dialog.winfo_height()) // 2, 0)
    dialog.geometry(f"+{x}+{y}")
    button_refs[default].focus_set()
    dialog.wait_window()
    return result["value"]


def _show_info(parent, title, message):
    _english_dialog(parent, title, message)


def _show_error(parent, title, message):
    _english_dialog(parent, title, message)


def _ask_yes_no(parent, title, message):
    return _english_dialog(parent, title, message, labels=("No", "Yes"), default="Yes") == "Yes"


def _nickname_dialog(parent):
    dialog = tk.Toplevel(parent)
    dialog.title("Welcome to QUADRA")
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.configure(bg="#FFFBF5")
    result = {"value": None}
    panel = tk.Frame(dialog, bg="#FFFBF5", padx=22, pady=18)
    panel.pack(fill="both", expand=True)
    tk.Label(panel, text="Welcome to QUADRA", bg="#FFFBF5", fg="#64263B",
             font=("Times New Roman", 15, "bold")).pack(anchor="w")
    tk.Label(panel, text="Choose a nickname to continue.", bg="#FFFBF5", fg="#786D70",
             font=("Times New Roman", 10)).pack(anchor="w", pady=(5, 12))
    nickname = tk.StringVar()
    entry = ttk.Entry(panel, textvariable=nickname, width=34)
    entry.pack(fill="x")
    actions = tk.Frame(panel, bg="#FFFBF5")
    actions.pack(anchor="e", pady=(16, 0))
    def finish(value):
        result["value"] = value
        dialog.destroy()
    tk.Button(actions, text="Cancel", width=10, relief="flat", bd=0, bg="#D8E9F2",
              fg="#64263B", font=("Times New Roman", 10, "bold"),
              command=lambda: finish(None)).pack(side="left", padx=(0, 8))
    tk.Button(actions, text="Continue", width=10, relief="flat", bd=0, bg="#EBC6CF",
              fg="#64263B", font=("Times New Roman", 10, "bold"),
              command=lambda: finish(nickname.get().strip())).pack(side="left")
    dialog.protocol("WM_DELETE_WINDOW", lambda: finish(None))
    dialog.bind("<Return>", lambda _event: finish(nickname.get().strip()))
    dialog.bind("<Escape>", lambda _event: finish(None))
    dialog.grab_set()
    dialog.update_idletasks()
    x = parent.winfo_rootx() + max((parent.winfo_width() - dialog.winfo_width()) // 2, 0)
    y = parent.winfo_rooty() + max((parent.winfo_height() - dialog.winfo_height()) // 2, 0)
    dialog.geometry(f"+{x}+{y}")
    entry.focus_set()
    dialog.wait_window()
    return result["value"]


class QuadraAgenda:
    WINE = "#64263B"
    WINE_TEXT = "#64263B"
    STAT_TEXT = "#64263B"
    BUTTON_TEXT = "#64263B"
    WINE_LIGHT = "#7A354C"
    CREAM = "#FFFBF5"
    BEIGE = "#F3EADF"
    PINK = "#EBC6CF"
    BLUE = "#D8E9F2"
    TEXT = "#382C31"
    MUTED = "#786D70"
    RED = "#A13E4C"
    GREEN = "#547B69"
    BORDER = "#E2D5CA"
    COMPLETED_BG = "#EEF5F8"
    COMPLETED_TEXT = "#526D78"
    CALENDAR_CELL = "#F5EFE8"
    OVERDUE_BG = "#F8E9EC"
    SELECTED_NAV_BG = "#7A354C"
    SELECTED_NAV_TEXT = "white"
    STAT_CARD_COLORS = ("#D9A6B3", "#E3BBC3", "#EBD1CD", "#F2E5D6")
    WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    DARK_THEME = {
        "WINE": "#21191F", "WINE_TEXT": "#F4EDF1", "STAT_TEXT": "#5A293C",
        "BUTTON_TEXT": "#5A293C", "WINE_LIGHT": "#40343D", "CREAM": "#28232A",
        "BEIGE": "#171519", "PINK": "#D9AEB9", "BLUE": "#DCE8EF",
        "TEXT": "#F4EDF1", "MUTED": "#C2B5BE", "RED": "#FF9CAB",
        "GREEN": "#9BC7A9", "BORDER": "#49414B", "COMPLETED_BG": "#303943",
        "COMPLETED_TEXT": "#D2E2E9", "CALENDAR_CELL": "#322D36",
        "OVERDUE_BG": "#4A3039", "SELECTED_NAV_BG": "#66525D",
        "SELECTED_NAV_TEXT": "#FFFFFF",
        "STAT_CARD_COLORS": ("#D9A6B3", "#E3BBC3", "#EBD1CD", "#F2E5D6"),
    }

    def __init__(self, window, manager, settings):
        self.window = window
        self.manager = manager
        self.settings = settings
        self.dark_mode = bool(settings.get("dark_mode", False))
        self.selected_task_ids = set()
        if self.dark_mode:
            self._apply_dark_palette()
        self.window._quadra_dark = self.dark_mode
        self.current_page = "Dashboard"
        self.calendar_month = date.today().replace(day=1)
        self.calendar_selected = date.today()
        self.window.title("QUADRA | Student Agenda")
        self.window.geometry("1180x760")
        self.window.minsize(980, 640)
        try:
            self.window.state("zoomed")
        except tk.TclError:
            pass
        self.window.configure(bg=self.BEIGE)
        self._setup_style()
        self.shell = tk.Frame(window, bg=self.BEIGE)
        self.shell.pack(fill="both", expand=True)
        self._build_sidebar()
        self.content = tk.Frame(self.shell, bg=self.BEIGE, padx=24, pady=20)
        self.content.pack(side="left", fill="both", expand=True)
        self.show_page("Dashboard")
        self.window.after(1000, self._check_reminders)

    def _setup_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=self.BEIGE)
        style.configure("TLabel", background=self.BEIGE, foreground=self.TEXT, font=("Times New Roman", 10))
        style.configure("Card.TLabel", background=self.CREAM, foreground=self.TEXT, font=("Times New Roman", 9))
        style.configure("Treeview", background=self.CREAM, fieldbackground=self.CREAM,
                        foreground=self.TEXT, rowheight=30, font=("Times New Roman", 9))
        style.configure("Treeview.Heading", background=self.PINK, foreground=self.STAT_TEXT,
                        font=("Times New Roman", 9, "bold"), relief="flat")
        style.map("Treeview", background=[("selected", self.WINE_LIGHT)], foreground=[("selected", "white")])
        style.configure("Soft.TButton", padding=(9, 6), background=self.PINK,
                        foreground=self.BUTTON_TEXT, font=("Times New Roman", 10))
        style.map("Soft.TButton", background=[("active", self.BLUE)])
        style.configure("Blue.TButton", padding=(9, 6), background=self.BLUE,
                        foreground=self.BUTTON_TEXT, font=("Times New Roman", 10))
        style.configure("TEntry", fieldbackground=self.CREAM, foreground=self.TEXT,
                        insertcolor=self.TEXT, padding=5)
        style.configure("TCombobox", fieldbackground=self.CREAM, foreground=self.TEXT, padding=4)
        style.map("TCombobox", fieldbackground=[("readonly", self.CREAM)],
                  foreground=[("readonly", self.TEXT)])

    def _apply_dark_palette(self):
        for key, value in self.DARK_THEME.items():
            setattr(self, key, value)

    def _toggle_dark_mode(self):
        self.dark_mode = not self.dark_mode
        self.settings["dark_mode"] = self.dark_mode
        if self.dark_mode:
            self._apply_dark_palette()
        else:
            for key in self.DARK_THEME:
                delattr(self, key)
        self.window._quadra_dark = self.dark_mode
        self.window.configure(bg=self.BEIGE)
        self.shell.configure(bg=self.BEIGE)
        self.content.configure(bg=self.BEIGE)
        save_settings(self.settings)
        self._setup_style()
        self.sidebar.destroy()
        self._build_sidebar()
        self.show_page(self.current_page)

    def _build_sidebar(self):
        sidebar = tk.Frame(self.shell, bg=self.WINE, width=205)
        self.sidebar = sidebar
        self.nav_buttons = {}
        if hasattr(self, "content") and self.content.winfo_exists():
            sidebar.pack(side="left", fill="y", before=self.content)
        else:
            sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="QUADRA", bg=self.WINE, fg="white",
                 font=("Cooper Black", 23)).pack(anchor="w", padx=22, pady=(25, 0))
        tk.Label(sidebar, text="Four Steps Ahead", bg=self.WINE, fg="#F0DDE2",
                 font=("Times New Roman", 10)).pack(anchor="w", padx=23, pady=(0, 20))
        self.nickname_label = tk.Label(sidebar, text=f"Hi, {self.settings['nickname']}!",
                                       bg=self.WINE, fg="#F0DDE2", font=("Times New Roman", 10, "italic"))
        self.nickname_label.pack(anchor="w", padx=22, pady=(0, 15))
        for label in ("Dashboard", "All Tasks", "Pending", "Completed", "Calendar", "Class Schedule"):
            selected = label == self.current_page
            button = tk.Button(sidebar, text=label, anchor="w", padx=18, pady=9, relief="flat", bd=0,
                               bg=self.SELECTED_NAV_BG if selected else self.WINE,
                               fg=self.SELECTED_NAV_TEXT if selected else "#F0DDE2",
                               activebackground=self.WINE_LIGHT, activeforeground="white",
                               highlightthickness=0, font=("Times New Roman", 10),
                               command=lambda page=label: self.show_page(page))
            button.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[label] = button

    def _clear_content(self):
        for child in self.content.winfo_children():
            child.destroy()

    def show_page(self, page):
        self.current_page = page
        for label, button in self.nav_buttons.items():
            selected = label == page
            button.configure(bg=self.SELECTED_NAV_BG if selected else self.WINE,
                             fg=self.SELECTED_NAV_TEXT if selected else "#F0DDE2")
        self._clear_content()
        if page == "Calendar":
            self._build_calendar()
        elif page == "Class Schedule":
            self._build_schedule()
        else:
            self._build_dashboard(page)

    def _page_heading(self, title, subtitle):
        header = tk.Frame(self.content, bg=self.BEIGE)
        header.pack(fill="x", pady=(0, 14))
        left = tk.Frame(header, bg=self.BEIGE)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=title, bg=self.BEIGE, fg=self.WINE_TEXT,
                 font=("Cooper Black", 21)).pack(anchor="w")
        tk.Label(left, text=subtitle, bg=self.BEIGE, fg=self.MUTED,
                 font=("Times New Roman", 10)).pack(anchor="w", pady=(3, 0))
        right = tk.Frame(header, bg=self.BEIGE)
        right.pack(side="right", anchor="n")
        tk.Label(right, text=date.today().strftime("%d %b %Y"), bg=self.BEIGE,
                 fg=self.MUTED, font=("Times New Roman", 9)).pack(side="left", padx=(0, 12))
        ttk.Button(right, text="Light Mode" if self.dark_mode else "Dark Mode",
                   style="Soft.TButton", command=self._toggle_dark_mode).pack(side="left")

    def _build_dashboard(self, page):
        title = "My Dashboard" if page == "Dashboard" else page
        self._page_heading(title, "Your assignments and exams at a glance")
        self._build_stat_cards()
        actions = tk.Frame(self.content, bg=self.BEIGE)
        actions.pack(fill="x", pady=(0, 10))
        ttk.Button(actions, text="+ Add task", style="Soft.TButton", command=self._task_dialog).pack(side="right")
        search_var = tk.StringVar()
        search = ttk.Entry(actions, textvariable=search_var, width=28)
        search.insert(0, "Search tasks")
        search.pack(side="left")
        search.bind("<FocusIn>", lambda _e: search.delete(0, "end") if search.get() == "Search tasks" else None)
        search.bind("<FocusOut>", lambda _e: search.insert(0, "Search tasks") if not search.get() else None)
        courses = sorted({task["course"] for task in self.manager.tasks if task.get("course")})
        self.course_filter_var = tk.StringVar(value="All courses")
        self.course_filter = ttk.Combobox(actions, textvariable=self.course_filter_var,
                                          values=("All courses", *courses), state="readonly", width=16)
        self.course_filter.pack(side="left", padx=(8, 0))
        initial_status = page if page in ("Pending", "Completed") else "All"
        self.status_filter_var = tk.StringVar(value=initial_status)
        self.status_filter = ttk.Combobox(actions, textvariable=self.status_filter_var,
                                          values=("All", "Pending", "Completed"), state="readonly", width=12)
        self.status_filter.pack(side="left", padx=(8, 0))
        self.sort_var = tk.StringVar(value="Deadline")
        self.sort_filter = ttk.Combobox(actions, textvariable=self.sort_var,
                                        values=("Deadline", "Priority"), state="readonly", width=11)
        self.sort_filter.pack(side="left", padx=(8, 0))
        for widget in (self.course_filter, self.status_filter, self.sort_filter):
            widget.bind("<<ComboboxSelected>>", lambda _event: self._populate_tasks(page, search_var.get()))

        body = tk.Frame(self.content, bg=self.BEIGE)
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3, uniform="dashboard")
        body.grid_columnconfigure(1, weight=2, uniform="dashboard")
        body.grid_rowconfigure(0, weight=1)
        card = tk.Frame(body, bg=self.CREAM, highlightbackground=self.BORDER, highlightthickness=1)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)
        tk.Label(card, text="Your Tasks", bg=self.CREAM, fg=self.WINE_TEXT,
                 font=("Times New Roman", 12, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 8))
        table_frame = tk.Frame(card, bg=self.CREAM)
        table_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        columns = ("select", "type", "title", "course", "deadline", "priority", "status")
        self.task_table = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        self.task_table.heading("select", text="☐", command=self._toggle_select_all)
        self.task_table.column("select", width=42, minwidth=42, anchor="center", stretch=False)
        for col, label, width in (("type", "Type", 82), ("title", "Task", 180), ("course", "Course", 100),
                                  ("deadline", "Deadline", 100), ("priority", "Priority", 75), ("status", "Status", 85)):
            self.task_table.heading(col, text=label)
            self.task_table.column(col, width=width, minwidth=55, anchor="w" if col in ("title", "course") else "center")
        self.task_table.tag_configure("overdue", background=self.OVERDUE_BG, foreground=self.RED)
        self.task_table.tag_configure("completed", background=self.COMPLETED_BG, foreground=self.COMPLETED_TEXT)
        self.task_table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.task_table.yview)
        self.task_table.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.task_table.bind("<Button-1>", self._checkbox_click)
        self.task_table.bind("<Double-1>", lambda _e: self._task_details())
        self.task_table.bind("<Return>", lambda _e: self._task_details())
        bottom = tk.Frame(card, bg=self.CREAM)
        bottom.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 12))
        for label, command in (("Edit selected", self._edit_selected), ("Notes & Files", self._task_details),
                               ("Complete / undo selected", self._toggle_selected), ("Delete selected", self._delete_selected)):
            ttk.Button(bottom, text=label, style="Blue.TButton", command=command).pack(side="left", padx=(0, 6))
        self.selection_count_var = tk.StringVar(value="Selected: 0")
        ttk.Label(bottom, textvariable=self.selection_count_var, style="Card.TLabel").pack(side="right", padx=6)
        side = tk.Frame(body, bg=self.BEIGE)
        side.grid(row=0, column=1, sticky="nsew")
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(1, weight=1)
        priority_card = tk.Frame(side, bg=self.CREAM, highlightbackground=self.BORDER, highlightthickness=1)
        priority_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        tk.Label(priority_card, text="Priority Overview", bg=self.CREAM, fg=self.WINE_TEXT,
                 font=("Times New Roman", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 2))
        self.priority_canvas = tk.Canvas(priority_card, height=132, bg=self.CREAM, highlightthickness=0)
        self.priority_canvas.pack(fill="x", padx=10, pady=(0, 8))
        self.priority_canvas.bind("<Configure>", lambda _event: self._draw_priority_chart())
        upcoming_card = tk.Frame(side, bg=self.CREAM, highlightbackground=self.BORDER, highlightthickness=1)
        upcoming_card.grid(row=1, column=0, sticky="nsew")
        tk.Label(upcoming_card, text="Upcoming Deadlines", bg=self.CREAM, fg=self.WINE_TEXT,
                 font=("Times New Roman", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 6))
        self.upcoming_list = tk.Frame(upcoming_card, bg=self.CREAM)
        self.upcoming_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.visible_task_ids = []
        search_var.trace_add("write", lambda *_: self._populate_tasks(page, search_var.get()))
        self._populate_tasks(page)
        self._draw_priority_chart()
        self._update_upcoming()

    def _build_stat_cards(self):
        cards = tk.Frame(self.content, bg=self.BEIGE)
        cards.pack(fill="x", pady=(0, 12))
        for column in range(4):
            cards.grid_columnconfigure(column, weight=1, uniform="stats")
        today = date.today().isoformat()
        counts = {
            "Total tasks": len(self.manager.tasks),
            "Completed": sum(task["completed"] for task in self.manager.tasks),
            "Pending": sum(not task["completed"] for task in self.manager.tasks),
            "Overdue": sum(not task["completed"] and task["deadline"] < today for task in self.manager.tasks),
        }
        colors = self.STAT_CARD_COLORS
        for column, (label, value) in enumerate(counts.items()):
            tile = tk.Frame(cards, bg=colors[column], padx=14, pady=10)
            tile.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
            tk.Label(tile, text=label, bg=colors[column], fg=self.STAT_TEXT,
                     font=("Times New Roman", 9, "bold")).pack(anchor="w")
            tk.Label(tile, text=str(value), bg=colors[column], fg=self.STAT_TEXT,
                     font=("Times New Roman", 20, "bold")).pack(anchor="w", pady=(3, 0))

    def _draw_priority_chart(self):
        canvas = getattr(self, "priority_canvas", None)
        if not canvas or not canvas.winfo_exists():
            return
        canvas.delete("all")
        width = max(canvas.winfo_width(), 220)
        priorities = (("High", self.WINE_LIGHT), ("Medium", "#C9839A"), ("Low", "#9DBFD0"))
        counts = {name: sum(task["priority"] == name and not task["completed"]
                            for task in self.manager.tasks) for name, _ in priorities}
        maximum = max(counts.values(), default=0) or 1
        bar_x = 72
        bar_width = max(width - bar_x - 38, 60)
        for index, (name, color) in enumerate(priorities):
            y = 16 + index * 36
            canvas.create_text(2, y + 8, text=name, anchor="w", fill=self.MUTED,
                               font=("Times New Roman", 9))
            canvas.create_rectangle(bar_x, y, bar_x + bar_width, y + 16,
                                    fill=self.BORDER, outline="")
            filled = bar_width * counts[name] / maximum if counts[name] else 0
            if filled:
                canvas.create_rectangle(bar_x, y, bar_x + filled, y + 16, fill=color, outline="")
            canvas.create_text(bar_x + bar_width + 14, y + 8, text=str(counts[name]),
                               anchor="center", fill=self.TEXT, font=("Times New Roman", 9, "bold"))

    def _update_upcoming(self):
        panel = getattr(self, "upcoming_list", None)
        if not panel or not panel.winfo_exists():
            return
        for child in panel.winfo_children():
            child.destroy()
        today = date.today().isoformat()
        pending = [task for task in self.manager.tasks if not task["completed"]]
        pending.sort(key=lambda task: task["deadline"])
        if not pending:
            tk.Label(panel, text="No pending tasks yet.", bg=self.CREAM, fg=self.MUTED,
                     font=("Times New Roman", 9)).pack(anchor="w", padx=5, pady=8)
            return
        for task in pending[:4]:
            overdue = task["deadline"] < today
            bg = self.OVERDUE_BG if overdue else self.CALENDAR_CELL
            row = tk.Frame(panel, bg=bg, padx=8, pady=7)
            row.pack(fill="x", pady=4)
            tk.Label(row, text=task["title"], bg=bg, fg=self.TEXT,
                     font=("Times New Roman", 9, "bold"), anchor="w").pack(fill="x")
            detail = f"{task['course']}  ·  {task['deadline']}"
            if overdue:
                detail += "  ·  Overdue"
            tk.Label(row, text=detail, bg=bg, fg=self.RED if overdue else self.MUTED,
                     font=("Times New Roman", 8), anchor="w").pack(fill="x", pady=(3, 0))

    def _populate_tasks(self, page, query=""):
        if not hasattr(self, "task_table") or not self.task_table.winfo_exists():
            return
        self.task_table.delete(*self.task_table.get_children())
        today = date.today().isoformat()
        query = "" if query == "Search tasks" else query.strip().casefold()
        self.current_query = query
        course_filter = self.course_filter_var.get() if hasattr(self, "course_filter_var") else "All courses"
        status_filter = self.status_filter_var.get() if hasattr(self, "status_filter_var") else "All"
        sort_by = self.sort_var.get() if hasattr(self, "sort_var") else "Deadline"
        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        tasks = list(self.manager.tasks)
        if sort_by == "Priority":
            tasks.sort(key=lambda task: (priority_order.get(task["priority"], 3), task["deadline"]))
        else:
            tasks.sort(key=lambda task: (task["deadline"], task["title"].casefold()))
        self.visible_task_ids = []
        for task in tasks:
            completed = task["completed"]
            overdue = not completed and task["deadline"] < today
            if status_filter == "Pending" and completed:
                continue
            if status_filter == "Completed" and not completed:
                continue
            if course_filter != "All courses" and task["course"] != course_filter:
                continue
            searchable = f"{task['title']} {task['course']} {task.get('type', 'Assignment')}".casefold()
            if query and query not in searchable:
                continue
            status = "Completed" if completed else ("Overdue" if overdue else "Pending")
            tag = "completed" if completed else ("overdue" if overdue else "")
            self.visible_task_ids.append(task["id"])
            self.task_table.insert("", "end", iid=str(task["id"]),
                                   values=("☑" if task["id"] in self.selected_task_ids else "☐",
                                           task.get("type", "Assignment"), task["title"], task["course"],
                                           task["deadline"], task["priority"], status),
                                   tags=(tag,) if tag else ())
        visible_set = set(self.visible_task_ids)
        self.selected_task_ids.intersection_update({task["id"] for task in self.manager.tasks})
        all_selected = bool(visible_set) and visible_set.issubset(self.selected_task_ids)
        self.task_table.heading("select", text="☑" if all_selected else "☐")
        if hasattr(self, "selection_count_var"):
            self.selection_count_var.set(f"Selected: {len(self.selected_task_ids)}")
        self._draw_priority_chart()
        self._update_upcoming()

    def _checkbox_click(self, event):
        if self.task_table.identify_column(event.x) != "#1":
            return
        row_id = self.task_table.identify_row(event.y)
        if not row_id:
            return
        task_id = int(row_id)
        if task_id in self.selected_task_ids:
            self.selected_task_ids.remove(task_id)
        else:
            self.selected_task_ids.add(task_id)
        self._populate_tasks(self.current_page, getattr(self, "current_query", ""))
        return "break"

    def _toggle_select_all(self):
        visible = set(getattr(self, "visible_task_ids", []))
        if not visible:
            return
        if visible.issubset(self.selected_task_ids):
            self.selected_task_ids.difference_update(visible)
        else:
            self.selected_task_ids.update(visible)
        self._populate_tasks(self.current_page, getattr(self, "current_query", ""))

    def _selected_tasks(self):
        ids = set(self.selected_task_ids)
        if not ids and hasattr(self, "task_table"):
            selected = self.task_table.selection()
            ids.update(int(row_id) for row_id in selected)
        tasks = [task for task in self.manager.tasks if task["id"] in ids]
        if not tasks:
            _show_info(self.window, "Select tasks", "Select one or more task checkboxes first.")
        return tasks

    def _selected_task(self):
        tasks = self._selected_tasks()
        if len(tasks) > 1:
            _show_info(self.window, "Select one task", "Choose only one task for Notes & Files.")
            return None
        return tasks[0] if tasks else None

    def _task_dialog(self, task=None):
        editing = task is not None
        dialog = tk.Toplevel(self.window)
        dialog.title("Edit task" if editing else "Add task")
        dialog.transient(self.window)
        dialog.grab_set()
        dialog.configure(bg=self.BEIGE)
        panel = tk.Frame(dialog, bg=self.CREAM, padx=20, pady=18)
        panel.pack(padx=16, pady=16)
        tk.Label(panel, text="Edit agenda item" if editing else "New agenda item", bg=self.CREAM,
                 fg=self.WINE_TEXT, font=("Times New Roman", 15, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        fields = {
            "Title": tk.StringVar(value=task["title"] if editing else ""),
            "Course": tk.StringVar(value=task["course"] if editing else ""),
            "Deadline (YYYY-MM-DD)": tk.StringVar(value=task["deadline"] if editing else ""),
            "Type": tk.StringVar(value=task.get("type", "Assignment") if editing else "Assignment"),
            "Priority": tk.StringVar(value=task["priority"] if editing else "Medium"),
        }
        for row, (label, variable) in enumerate(fields.items(), start=1):
            tk.Label(panel, text=label, bg=self.CREAM, fg=self.TEXT,
                     font=("Times New Roman", 9, "bold")).grid(row=row, column=0, sticky="w", padx=(0, 15), pady=6)
            options = {"Type": TaskManager.TYPES, "Priority": TaskManager.PRIORITIES}
            if label in options:
                widget = ttk.Combobox(panel, textvariable=variable, values=options[label], state="readonly", width=27)
            else:
                widget = ttk.Entry(panel, textvariable=variable, width=30)
            widget.grid(row=row, column=1, sticky="ew", pady=6)
        def save():
            values = [fields[key].get() for key in ("Title", "Course", "Deadline (YYYY-MM-DD)", "Priority", "Type")]
            previous = deepcopy(self.manager.tasks)
            try:
                if editing:
                    self.manager.edit_task(task["id"], *values)
                else:
                    self.manager.add_task(*values)
                save_tasks(self.manager.tasks)
            except (ValueError, OSError) as error:
                self.manager.tasks = previous
                _show_error(dialog, "Could not save", str(error))
                return
            dialog.destroy()
            self.show_page(self.current_page)
        ttk.Button(panel, text="Save", style="Soft.TButton", command=save).grid(row=6, column=1, sticky="e", pady=(12, 0))

    def _edit_selected(self):
        tasks = self._selected_tasks()
        if len(tasks) == 1:
            self._task_dialog(tasks[0])
        elif len(tasks) > 1:
            self._multi_edit_dialog(tasks)

    def _multi_edit_dialog(self, tasks):
        dialog = tk.Toplevel(self.window)
        dialog.title(f"Edit {len(tasks)} selected tasks")
        dialog.geometry("1000x560")
        dialog.minsize(850, 420)
        dialog.transient(self.window)
        dialog.grab_set()
        dialog.configure(bg=self.BEIGE)
        tk.Label(dialog, text="Edit selected tasks", bg=self.BEIGE, fg=self.WINE_TEXT,
                 font=("Times New Roman", 14, "bold")).pack(anchor="w", padx=16, pady=(14, 4))
        tk.Label(dialog, text="Update each row, then save all changes.", bg=self.BEIGE,
                 fg=self.MUTED).pack(anchor="w", padx=16, pady=(0, 10))
        container = tk.Frame(dialog, bg=self.BEIGE)
        container.pack(fill="both", expand=True, padx=16)
        canvas = tk.Canvas(container, bg=self.BEIGE, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        rows = tk.Frame(canvas, bg=self.BEIGE)
        rows.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
        window_id = canvas.create_window((0, 0), window=rows, anchor="nw")
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window_id, width=event.width))
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        headers = ("Title", "Course", "Deadline", "Type", "Priority")
        for column, heading in enumerate(headers):
            tk.Label(rows, text=heading, bg=self.BEIGE, fg=self.WINE_TEXT,
                     font=("Times New Roman", 9, "bold")).grid(row=0, column=column, sticky="w", padx=4, pady=5)
        editors = []
        for row, task in enumerate(tasks, start=1):
            values = {
                "Title": tk.StringVar(value=task["title"]),
                "Course": tk.StringVar(value=task["course"]),
                "Deadline": tk.StringVar(value=task["deadline"]),
                "Type": tk.StringVar(value=task.get("type", "Assignment")),
                "Priority": tk.StringVar(value=task["priority"]),
            }
            widths = (20, 13, 13, 12, 12)
            for column, key in enumerate(headers):
                if key == "Type":
                    widget = ttk.Combobox(rows, textvariable=values[key], values=TaskManager.TYPES,
                                          state="readonly", width=widths[column])
                elif key == "Priority":
                    widget = ttk.Combobox(rows, textvariable=values[key], values=TaskManager.PRIORITIES,
                                          state="readonly", width=widths[column])
                else:
                    widget = ttk.Entry(rows, textvariable=values[key], width=widths[column])
                widget.grid(row=row, column=column, sticky="ew", padx=4, pady=4)
            editors.append((task["id"], values))
        def save_all():
            previous = [task.copy() for task in self.manager.tasks]
            try:
                for task_id, values in editors:
                    self.manager.edit_task(task_id, values["Title"].get(), values["Course"].get(),
                                           values["Deadline"].get(), values["Priority"].get(), values["Type"].get())
                save_tasks(self.manager.tasks)
            except (ValueError, OSError) as error:
                self.manager.tasks = previous
                _show_error(dialog, "Could not save", str(error))
                return
            dialog.destroy()
            self.show_page(self.current_page)
        ttk.Button(dialog, text="Save all changes", style="Soft.TButton", command=save_all).pack(anchor="e", padx=16, pady=12)

    def _toggle_selected(self):
        tasks = self._selected_tasks()
        if not tasks:
            return
        set_completed = not all(task["completed"] for task in tasks)
        for task in tasks:
            task["completed"] = set_completed
        save_tasks(self.manager.tasks)
        self.selected_task_ids.clear()
        self.show_page(self.current_page)

    def _delete_selected(self):
        tasks = self._selected_tasks()
        if tasks and _ask_yes_no(self.window, "Delete tasks", f"Delete {len(tasks)} selected task(s)?"):
            for task in tasks:
                self.manager.delete_task(task["id"])
            save_tasks(self.manager.tasks)
            self.selected_task_ids.clear()
            self.show_page(self.current_page)

    def _task_details(self):
        task = self._selected_task()
        if not task:
            return
        dialog = tk.Toplevel(self.window)
        dialog.title(f"Notes & files | {task['title']}")
        dialog.geometry("620x500")
        dialog.transient(self.window)
        dialog.grab_set()
        dialog.configure(bg=self.BEIGE)
        tk.Label(dialog, text=f"{task.get('type', 'Assignment')}: {task['title']}", bg=self.BEIGE,
                 fg=self.WINE_TEXT, font=("Times New Roman", 15, "bold")).pack(anchor="w", padx=16, pady=(14, 4))
        tk.Label(dialog, text=f"{task['course']}  ·  Deadline: {task['deadline']}", bg=self.BEIGE,
                 fg=self.MUTED, font=("Times New Roman", 10)).pack(anchor="w", padx=16, pady=(0, 10))
        notes = tk.Text(dialog, wrap="word", height=14, bg=self.CREAM, fg=self.TEXT,
                        font=("Times New Roman", 11), relief="flat", padx=10, pady=8)
        notes.pack(fill="both", expand=True, padx=16, pady=(0, 10))
        notes.insert("1.0", task.get("notes", ""))
        attachment_text = tk.StringVar(value=Path(task["attachment"]).name if task.get("attachment") else "No file attached")
        row = tk.Frame(dialog, bg=self.BEIGE)
        row.pack(fill="x", padx=16, pady=(0, 10))
        ttk.Button(row, text="Attach file", style="Blue.TButton", command=lambda: self._attach_file(task, attachment_text)).pack(side="left")
        tk.Label(row, textvariable=attachment_text, bg=self.BEIGE, fg=self.MUTED).pack(side="left", padx=10)
        if task.get("attachment"):
            ttk.Button(row, text="Open file", style="Blue.TButton", command=lambda: self._open_attachment(task)).pack(side="right")
        def save_notes():
            task["notes"] = notes.get("1.0", "end-1c")
            save_tasks(self.manager.tasks)
            dialog.destroy()
        ttk.Button(dialog, text="Save notes", style="Soft.TButton", command=save_notes).pack(anchor="e", padx=16, pady=(0, 14))

    def _attach_file(self, task, label):
        source = filedialog.askopenfilename(
            parent=self.window, title="Choose a file",
            filetypes=(("Common files", "*.pdf *.doc *.docx *.png *.jpg *.jpeg *.txt"), ("All files", "*.*")),
        )
        if not source:
            return
        folder = Path(__file__).with_name("attachments")
        folder.mkdir(exist_ok=True)
        target = folder / f"{uuid4().hex[:8]}_{Path(source).name}"
        try:
            shutil.copy2(source, target)
            task["attachment"] = str(target.relative_to(Path(__file__).parent))
            save_tasks(self.manager.tasks)
            label.set(target.name)
        except OSError as error:
            _show_error(self.window, "Attachment error", str(error))

    def _open_attachment(self, task):
        path = (Path(__file__).parent / task.get("attachment", "")).resolve()
        if not path.is_file():
            _show_error(self.window, "File not found", "The attached file could not be found.")
            return
        webbrowser.open(path.as_uri())

    def _build_calendar(self):
        self._page_heading("Calendar", "See assignments and exams by date")
        bar = tk.Frame(self.content, bg=self.BEIGE)
        bar.pack(fill="x", pady=(0, 10))
        ttk.Button(bar, text="‹ Previous", style="Blue.TButton", command=lambda: self._move_month(-1)).pack(side="left")
        ttk.Button(bar, text="Next ›", style="Blue.TButton", command=lambda: self._move_month(1)).pack(side="right")
        self.month_label = tk.Label(bar, text="", bg=self.BEIGE, fg=self.WINE_TEXT, font=("Times New Roman", 15, "bold"))
        self.month_label.pack()
        self.calendar_grid = tk.Frame(self.content, bg=self.CREAM, padx=8, pady=8)
        self.calendar_grid.pack(fill="both", expand=True)
        self._render_calendar()
        self.calendar_events = tk.Frame(self.content, bg=self.BEIGE)
        self.calendar_events.pack(fill="x", pady=(10, 0))
        self._show_calendar_events()

    def _move_month(self, offset):
        year, month = self.calendar_month.year, self.calendar_month.month + offset
        if month == 0:
            year, month = year - 1, 12
        elif month == 13:
            year, month = year + 1, 1
        self.calendar_month = date(year, month, 1)
        self._render_calendar()

    def _render_calendar(self):
        for child in self.calendar_grid.winfo_children():
            child.destroy()
        self.month_label.configure(text=self.calendar_month.strftime("%B %Y"))
        for col, name in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
            tk.Label(self.calendar_grid, text=name, bg=self.PINK, fg=self.WINE_TEXT,
                     font=("Times New Roman", 10, "bold"), padx=8, pady=7).grid(row=0, column=col, sticky="nsew", padx=2, pady=2)
            self.calendar_grid.grid_columnconfigure(col, weight=1, uniform="days")
        for row, week in enumerate(calendar.monthcalendar(self.calendar_month.year, self.calendar_month.month), start=1):
            self.calendar_grid.grid_rowconfigure(row, weight=1, uniform="weeks")
            for col, day in enumerate(week):
                if day == 0:
                    tk.Label(self.calendar_grid, text="", bg=self.CREAM).grid(row=row, column=col, sticky="nsew", padx=2, pady=2)
                    continue
                selected_date = date(self.calendar_month.year, self.calendar_month.month, day)
                count = sum(task["deadline"] == selected_date.isoformat() for task in self.manager.tasks)
                label = f"{day}" + (f"\n{count} item{'s' if count != 1 else ''}" if count else "")
                chosen = selected_date == self.calendar_selected
                button = tk.Button(self.calendar_grid, text=label, relief="flat", bg=self.PINK if chosen else self.CALENDAR_CELL,
                                   fg=self.WINE_TEXT, activebackground=self.BLUE, font=("Times New Roman", 10),
                                   command=lambda picked=selected_date: self._select_calendar_date(picked))
                button.grid(row=row, column=col, sticky="nsew", padx=2, pady=2)

    def _select_calendar_date(self, selected):
        self.calendar_selected = selected
        self._render_calendar()
        self._show_calendar_events()

    def _show_calendar_events(self):
        if not hasattr(self, "calendar_events"):
            return
        for child in self.calendar_events.winfo_children():
            child.destroy()
        tk.Label(self.calendar_events, text=self.calendar_selected.strftime("%A, %d %B %Y"), bg=self.BEIGE,
                 fg=self.WINE_TEXT, font=("Times New Roman", 12, "bold")).pack(anchor="w")
        items = [task for task in self.manager.tasks if task["deadline"] == self.calendar_selected.isoformat()]
        if not items:
            tk.Label(self.calendar_events, text="No assignments or exams on this date.", bg=self.BEIGE,
                     fg=self.MUTED).pack(anchor="w", pady=4)
        for task in items:
            tk.Label(self.calendar_events, text=f"• {task.get('type', 'Assignment')}: {task['title']} — {task['course']}",
                     bg=self.BEIGE, fg=self.TEXT).pack(anchor="w", pady=2)

    def _build_schedule(self):
        self._page_heading("Class Schedule", "Your weekly timetable • Click a class to select it")
        actions = tk.Frame(self.content, bg=self.BEIGE)
        actions.pack(fill="x", pady=(0, 10))
        ttk.Button(actions, text="+ Add class", style="Soft.TButton", command=self._class_dialog).pack(side="right")
        ttk.Button(actions, text="Edit class", style="Blue.TButton", command=self._edit_class).pack(side="right", padx=(6, 0))
        ttk.Button(actions, text="Delete class", style="Blue.TButton", command=self._delete_class).pack(side="right", padx=(6, 0))
        self.schedule_grid = tk.Frame(self.content, bg=self.CREAM)
        self.schedule_grid.pack(fill="both", expand=True)
        for column in range(7):
            self.schedule_grid.grid_columnconfigure(column, weight=1, uniform="weekdays")
        self.schedule_footer = tk.Label(self.content, text="", bg=self.BEIGE, fg=self.MUTED,
                                        font=("Times New Roman", 9))
        self.schedule_footer.pack(anchor="w", pady=(8, 0))
        self.selected_class_index = None
        self._populate_classes()

    def _populate_classes(self):
        for child in self.schedule_grid.winfo_children():
            child.destroy()
        day_short = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
        for column, day in enumerate(self.WEEKDAYS):
            tk.Label(self.schedule_grid, text=day_short[column], bg=self.WINE, fg="white",
                     font=("Times New Roman", 10, "bold"), padx=6, pady=9).grid(
                         row=0, column=column, sticky="nsew", padx=2, pady=(2, 0))
            day_panel = tk.Frame(self.schedule_grid, bg=self.CREAM, highlightbackground=self.BORDER,
                                 highlightthickness=1, padx=5, pady=6)
            day_panel.grid(row=1, column=column, sticky="nsew", padx=2, pady=2)
            classes = [(index, item) for index, item in enumerate(self.settings["classes"])
                       if item.get("day") == day]
            classes.sort(key=lambda pair: pair[1].get("start", ""))
            if not classes:
                tk.Label(day_panel, text="No classes", bg=self.CREAM, fg=self.MUTED,
                         font=("Times New Roman", 9)).pack(expand=True, fill="both", pady=12)
            for class_index, item in classes:
                chosen = class_index == self.selected_class_index
                bg = self.PINK if chosen else self.CALENDAR_CELL
                card = tk.Frame(day_panel, bg=bg, padx=7, pady=7,
                                highlightbackground=self.WINE if chosen else self.BORDER,
                                highlightthickness=1)
                card.pack(fill="x", pady=4)
                for text, bold in ((item["course"], True),
                                   (f"{item['start']} – {item['end']}", False),
                                   (item.get("location", ""), False)):
                    if text:
                        label = tk.Label(card, text=text, bg=bg, fg=self.STAT_TEXT if bold else self.TEXT,
                                         font=("Times New Roman", 9, "bold" if bold else "normal"),
                                         anchor="w", justify="left", wraplength=125)
                        label.pack(fill="x")
                        label.bind("<Button-1>", lambda _event, i=class_index: self._select_class(i))
                card.bind("<Button-1>", lambda _event, i=class_index: self._select_class(i))
        self.schedule_grid.grid_rowconfigure(1, weight=1)
        self.schedule_footer.configure(text=f"{len(self.settings['classes'])} classes per week")

    def _select_class(self, index):
        self.selected_class_index = index
        self._populate_classes()

    def _class_dialog(self, index=None):
        old = self.settings["classes"][index] if index is not None else {}
        dialog = tk.Toplevel(self.window)
        dialog.title("Edit class" if old else "Add class")
        dialog.transient(self.window)
        dialog.grab_set()
        dialog.configure(bg=self.BEIGE)
        panel = tk.Frame(dialog, bg=self.CREAM, padx=18, pady=16)
        panel.pack(padx=14, pady=14)
        fields = {"Day": tk.StringVar(value=old.get("day", "Monday")),
                  "Course": tk.StringVar(value=old.get("course", "")),
                  "Start (HH:MM)": tk.StringVar(value=old.get("start", "09:00")),
                  "End (HH:MM)": tk.StringVar(value=old.get("end", "10:00")),
                  "Room / Location": tk.StringVar(value=old.get("location", ""))}
        for row, (label, value) in enumerate(fields.items()):
            tk.Label(panel, text=label, bg=self.CREAM, fg=self.TEXT).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=5)
            widget = ttk.Combobox(panel, textvariable=value, values=self.WEEKDAYS, state="readonly", width=24) if label == "Day" else ttk.Entry(panel, textvariable=value, width=27)
            widget.grid(row=row, column=1, pady=5)
        def save():
            item = {"day": fields["Day"].get(), "course": fields["Course"].get().strip(),
                    "start": fields["Start (HH:MM)"].get().strip(), "end": fields["End (HH:MM)"].get().strip(),
                    "location": fields["Room / Location"].get().strip()}
            try:
                start = datetime.strptime(item["start"], "%H:%M")
                end = datetime.strptime(item["end"], "%H:%M")
                if end <= start:
                    raise ValueError("End time must be after start time.")
                for other_index, other in enumerate(self.settings["classes"]):
                    if other_index == index or other["day"] != item["day"]:
                        continue
                    other_start = datetime.strptime(other["start"], "%H:%M")
                    other_end = datetime.strptime(other["end"], "%H:%M")
                    if start < other_end and other_start < end:
                        raise ValueError("This class overlaps with " + other["course"] + ".")
                if not item["course"]:
                    raise ValueError("Enter a course name.")
            except ValueError as error:
                _show_error(dialog, "Invalid class", str(error) or "Use 24-hour time such as 09:30.")
                return
            if index is None:
                self.settings["classes"].append(item)
            else:
                self.settings["classes"][index] = item
            save_settings(self.settings)
            self.selected_class_index = None
            dialog.destroy()
            self.show_page("Class Schedule")
        ttk.Button(panel, text="Save class", style="Soft.TButton", command=save).grid(row=len(fields), column=1, sticky="e", pady=(10, 0))

    def _class_index(self):
        if self.selected_class_index is None:
            _show_info(self.window, "Select a class", "Click a class card first.")
            return None
        return self.selected_class_index

    def _edit_class(self):
        index = self._class_index()
        if index is not None:
            self._class_dialog(index)

    def _delete_class(self):
        index = self._class_index()
        if index is not None and _ask_yes_no(self.window, "Delete class", "Remove this class from the schedule?"):
            self.settings["classes"].pop(index)
            save_settings(self.settings)
            self.selected_class_index = None
            self.show_page("Class Schedule")

    def _check_reminders(self):
        today = date.today()
        alerts = []
        changed = False
        for task in self.manager.tasks:
            if task["completed"]:
                continue
            due = datetime.strptime(task["deadline"], "%Y-%m-%d").date()
            delta = (due - today).days
            sent = task.setdefault("reminders_sent", [])
            if delta < 0 and "overdue" not in sent:
                alerts.append(f"Overdue: {task['title']} ({task['course']}). Its deadline has passed.")
                sent.append("overdue")
                changed = True
            elif delta in (7, 3, 0) and f"reminder-{delta}" not in sent:
                alerts.append(f"Reminder: {task['title']} ({task['course']}). Check its deadline in QUADRA.")
                sent.append(f"reminder-{delta}")
                changed = True
        if changed:
            save_tasks(self.manager.tasks)
        if alerts:
            _show_info(self.window, "QUADRA reminders", "\n\n".join(alerts))
        self.window.after(60_000, self._check_reminders)


def _ask_nickname(window, settings):
    if settings.get("nickname", "").strip():
        return True
    while True:
        nickname = _nickname_dialog(window)
        if nickname is None:
            return False
        if nickname:
            settings["nickname"] = nickname
            save_settings(settings)
            return True
        _show_info(window, "Nickname", "Please enter a nickname.")


def main():
    window = tk.Tk()
    window.withdraw()
    try:
        manager = TaskManager(load_tasks())
        settings = load_settings()
    except (OSError, ValueError) as error:
        window.deiconify()
        _show_error(window, "Loading error", f"Could not load QUADRA data:\n{error}")
        window.destroy()
        return
    window.deiconify()
    image_path = Path(__file__).with_name("quadra_splash.png")
    try:
        width, height = window.winfo_screenwidth(), window.winfo_screenheight()
        window.attributes("-fullscreen", True)
        image = Image.open(image_path).convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(image, master=window)
        window.splash_image = photo
        tk.Label(window, image=photo, bd=0).pack(fill="both", expand=True)
        window.update_idletasks()
    except (tk.TclError, OSError):
        for child in window.winfo_children():
            child.destroy()
        window.attributes("-fullscreen", False)
        if _ask_nickname(window, settings):
            QuadraAgenda(window, manager, settings)
        else:
            window.destroy()
    else:
        def open_agenda():
            if not _ask_nickname(window, settings):
                window.destroy()
                return
            for child in window.winfo_children():
                child.destroy()
            window.attributes("-fullscreen", False)
            QuadraAgenda(window, manager, settings)
        window.after(1440, open_agenda)
    window.mainloop()


if __name__ == "__main__":
    main()
