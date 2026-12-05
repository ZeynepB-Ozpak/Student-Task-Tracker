import calendar
import shutil
import tkinter as tk
from tkinter import ttk, messagebox
from copy import deepcopy
from datetime import date
import re
from pathlib import Path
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

    MONTH_NAMES = (
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    )
    DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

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
            self.window.attributes("-zoomed", True)
        self.window.configure(bg=self.COLORS["beige"])

        self.search_var = tk.StringVar()
        self.course_filter_var = tk.StringVar(value="All courses")
        self.status_var = tk.StringVar(value="All")
        self.sort_var = tk.StringVar(value="Deadline")
        self.selected_task_ids = set()
        self.selection_count_var = tk.StringVar(value="Selected: 0")
        self.stat_vars = {
            "total": tk.StringVar(value="0"),
            "completed": tk.StringVar(value="0"),
            "pending": tk.StringVar(value="0"),
            "overdue": tk.StringVar(value="0"),
        }

        self._configure_style()
        self._build_interface()
        self.refresh()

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

        tk.Label(
            sidebar,
            text="QUADRA",
            bg=self.COLORS["wine"],
            fg="white",
            font=("Cooper Black", 23),
        ).pack(anchor="w", padx=22, pady=(25, 0))
        tk.Label(
            sidebar,
            text="Four Steps Ahead",
            bg=self.COLORS["wine"],
            fg="#F0DDE2",
            font=("Times New Roman", 10),
        ).pack(anchor="w", padx=23, pady=(0, 28))

        self._nav_button(sidebar, "Dashboard", "All", selected=True)
        self._nav_button(sidebar, "All Tasks", "All")
        self._nav_button(sidebar, "Pending", "Pending")
        self._nav_button(sidebar, "Completed", "Completed")

    def _nav_button(self, parent, text, status, selected=False):
        button = tk.Button(
            parent,
            text=text,
            anchor="w",
            padx=18,
            pady=9,
            relief="flat",
            bd=0,
            bg=self.COLORS["wine_light"] if selected else self.COLORS["wine"],
            fg="white" if selected else "#F0DDE2",
            activebackground=self.COLORS["wine_light"],
            activeforeground="white",
            font=("Times New Roman", 10, "bold" if selected else "normal"),
            command=lambda value=status: self.set_status(value),
        )
        button.pack(fill="x", padx=10, pady=2)

    def _build_header(self, parent):
        header = tk.Frame(parent, bg=self.COLORS["beige"])
        header.pack(fill="x", pady=(0, 16))

        left = tk.Frame(header, bg=self.COLORS["beige"])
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

        task_card = tk.Frame(
            body,
            bg=self.COLORS["cream"],
            highlightbackground=self.COLORS["border"],
            highlightthickness=1,
        )
        task_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        task_card.grid_rowconfigure(1, weight=1)
        task_card.grid_columnconfigure(0, weight=1)

        tk.Label(
            task_card,
            text="Your Tasks",
            bg=self.COLORS["cream"],
            fg=self.COLORS["wine"],
            font=("Times New Roman", 12, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 8))

        table_frame = tk.Frame(task_card, bg=self.COLORS["cream"])
        table_frame.grid(row=1, column=0, sticky="nsew", padx=10)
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
        self.table.bind("<Button-1>", self._checkbox_click)

        task_actions = tk.Frame(task_card, bg=self.COLORS["cream"])
        task_actions.grid(row=2, column=0, sticky="ew", padx=12, pady=11)
        for label, command, style in (
            ("Edit", self.edit_selected, "Soft.TButton"),
            ("Delete selected", self.delete_selected, "Soft.TButton"),
            ("Complete / undo selected", self.toggle_selected, "Blue.TButton"),
        ):
            ttk.Button(task_actions, text=label, command=command, style=style).pack(
                side="left", padx=(0, 6)
            )
        ttk.Label(
            task_actions, textvariable=self.selection_count_var, style="Card.TLabel"
        ).pack(side="right", padx=(6, 2))

        side = tk.Frame(body, bg=self.COLORS["beige"])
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

        self.table.bind("<<TreeviewSelect>>", self.fill_form)

    def set_status(self, status):
        self.status_var.set(status)
        self.refresh()

    def _selected_id(self):
        selection = self.table.selection()
        if not selection:
            raise ValueError("Select a task from the list first.")
        return int(selection[0])

    def _selected_ids(self):
        selected = [task["id"] for task in self.manager.tasks
                    if task["id"] in self.selected_task_ids]
        if not selected:
            raise ValueError("Select at least one task from the list first.")
        return selected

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

    def _perform_action(self, action):
        previous_tasks = deepcopy(self.manager.tasks)
        try:
            action()
            save_tasks(self.manager.tasks)
        except (ValueError, OSError) as error:
            self.manager.tasks = previous_tasks
            messagebox.showerror("Error", str(error), parent=self.window)
            return False
        self.refresh()
        return True

    def add_task_dialog(self):
        self._task_dialog()

    def edit_selected(self):
        try:
            task_ids = self._selected_ids()
            tasks = [self.manager.find_task(task_id) for task_id in task_ids]
        except ValueError as error:
            messagebox.showwarning("Selection", str(error), parent=self.window)
            return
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
        dialog.configure(bg=self.COLORS["beige"])
        tk.Label(
            dialog,
            text="Edit each selected task, then save all changes",
            bg=self.COLORS["beige"], fg=self.COLORS["wine"],
            font=("Times New Roman", 13, "bold"),
        ).pack(anchor="w", padx=16, pady=(14, 8))

        container = tk.Frame(dialog, bg=self.COLORS["beige"])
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
        for row_index, task in enumerate(tasks):
            card = tk.Frame(
                rows_frame, bg=self.COLORS["cream"], padx=10, pady=8,
                highlightbackground=self.COLORS["border"], highlightthickness=1,
            )
            card.pack(fill="x", pady=(0, 8))
            tk.Label(
                card, text=f'Task {row_index + 1}: {task["title"]}',
                bg=self.COLORS["cream"], fg=self.COLORS["wine"],
                font=("Times New Roman", 10, "bold"),
            ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 5))
            values = {
                "Title": tk.StringVar(value=task["title"]),
                "Course": tk.StringVar(value=task["course"]),
                "Deadline": tk.StringVar(value=task["deadline"]),
                "Type": tk.StringVar(value=task.get("type", "Assignment")),
                "Priority": tk.StringVar(value=task["priority"]),
            }
            for column, (key, label, width) in enumerate((
                ("title", "Title", 22), ("course", "Course", 13),
                ("deadline", "Deadline", 13), ("priority", "Priority", 11),
            )):
                tk.Label(
                    card, text=label, bg=self.COLORS["cream"],
                    fg=self.COLORS["muted"], font=("Times New Roman", 8),
                ).grid(row=1, column=column, sticky="w", padx=(0, 6))
                if key == "priority":
                    widget = ttk.Combobox(
                        card, textvariable=values[key], values=TaskManager.PRIORITIES,
                        state="readonly", width=width,
                    )
                else:
                    widget = ttk.Entry(rows, textvariable=values[key], width=widths[column])
                widget.grid(row=row, column=column, sticky="ew", padx=4, pady=4)
            editors.append((task["id"], values))
        def save_all():
            previous = [task.copy() for task in self.manager.tasks]
            try:
                for task_id, values in editors:
                    self.manager.edit_task(
                        task_id, values["title"].get(), values["course"].get(),
                        values["deadline"].get(), values["priority"].get(),
                    )
            if self._perform_action(update_tasks):
                dialog.destroy()

        ttk.Button(
            dialog, text="Save all changes", style="Soft.TButton", command=save_all
        ).pack(anchor="e", padx=16, pady=12)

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

    def _task_dialog(self, task=None):
        editing = task is not None
        dialog = tk.Toplevel(self.window)
        dialog.title(f"Notes & files | {task['title']}")
        dialog.geometry("620x500")
        dialog.transient(self.window)
        dialog.grab_set()
        dialog.configure(bg=self.COLORS["beige"])

        panel = tk.Frame(
            dialog,
            bg=self.COLORS["cream"],
            padx=20,
            pady=18,
            highlightbackground=self.COLORS["border"],
            highlightthickness=1,
        )
        panel.pack(padx=16, pady=16)

        tk.Label(
            panel,
            text="Edit task" if editing else "New task",
            bg=self.COLORS["cream"],
            fg=self.COLORS["wine"],
            font=("Times New Roman", 15, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        title_var = tk.StringVar(value=task["title"] if editing else "")
        course_var = tk.StringVar(value=task["course"] if editing else "")
        deadline_var = tk.StringVar(value=task["deadline"] if editing else "")
        priority_var = tk.StringVar(value=task["priority"] if editing else "Medium")

        fields = (
            ("Title", title_var, "entry"),
            ("Course", course_var, "entry"),
            ("Deadline (YYYY-MM-DD)", deadline_var, "entry"),
            ("Priority", priority_var, "priority"),
        )
        for row, (label, variable, field_type) in enumerate(fields, start=1):
            tk.Label(
                panel,
                text=label,
                bg=self.COLORS["cream"],
                fg=self.COLORS["text"],
                font=("Times New Roman", 9, "bold"),
            ).grid(row=row, column=0, sticky="w", padx=(0, 16), pady=6)
            if field_type == "priority":
                widget = ttk.Combobox(
                    panel,
                    textvariable=variable,
                    values=TaskManager.PRIORITIES,
                    state="readonly",
                    width=28,
                )
            else:
                widget = ttk.Entry(panel, textvariable=variable, width=31)
            widget.grid(row=row, column=1, sticky="ew", pady=6)
            if label == "Deadline (YYYY-MM-DD)":
                self._bind_date_autofill(widget, variable)

        def save_dialog():
            values = (
                title_var.get(),
                course_var.get(),
                deadline_var.get(),
                priority_var.get(),
            )
            if editing:
                action = lambda: self.manager.edit_task(task["id"], *values)
            else:
                action = lambda: self.manager.add_task(*values)
            if self._perform_action(action):
                dialog.destroy()

        ttk.Button(
            panel,
            text="Save changes" if editing else "Add task",
            style="Soft.TButton",
            command=save_dialog,
        ).grid(row=5, column=1, sticky="e", pady=(13, 0))

    def _select_calendar_date(self, selected):
        self.calendar_selected = selected
        self._render_calendar()
        self._show_calendar_events()

    def _show_calendar_events(self):
        if not hasattr(self, "calendar_events"):
            return
        prompt = (
            f'Delete "{tasks[0]["title"]}"?'
            if len(tasks) == 1
            else f"Delete the {len(tasks)} selected tasks?"
        )
        if messagebox.askyesno("Delete tasks", prompt, parent=self.window):
            self._perform_action(
                lambda: [self.manager.delete_task(task_id) for task_id in task_ids]
            )

    def toggle_selected(self):
        try:
            task_ids = self._selected_ids()
        except ValueError as error:
            messagebox.showwarning("Selection", str(error), parent=self.window)
            return
        selected = [self.manager.find_task(task_id) for task_id in task_ids]
        mark_complete = not all(task["completed"] for task in selected)

        def set_selected_status():
            for task in selected:
                task["completed"] = mark_complete

        self._perform_action(set_selected_status)

    def fill_form(self, _event=None):
        # Selection stays in the table; edit opens a separate form window.
        return

    def refresh(self):
        self.table.delete(*self.table.get_children())
        existing_ids = {task["id"] for task in self.manager.tasks}
        self.selected_task_ids.intersection_update(existing_ids)

        courses = sorted({task["course"] for task in self.manager.tasks if task["course"]})
        course_options = ("All courses", *courses)
        self.course_filter.configure(values=course_options)
        if self.course_filter_var.get() not in course_options:
            self.course_filter_var.set("All courses")

        query = self.search_var.get().strip().casefold()
        if query == "search tasks":
            query = ""
        course_filter = self.course_filter_var.get()
        status_filter = self.status_var.get()
        tasks = list(self.manager.tasks)

        if query:
            tasks = [task for task in tasks if query in task["title"].casefold()]
        if course_filter != "All courses":
            tasks = [task for task in tasks if task["course"] == course_filter]
        if status_filter == "Pending":
            tasks = [task for task in tasks if not task["completed"]]
        elif status_filter == "Completed":
            tasks = [task for task in tasks if task["completed"]]

        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        if self.sort_var.get() == "Priority":
            tasks.sort(key=lambda task: priority_order[task["priority"]])
        else:
            tasks.sort(key=lambda task: task["deadline"])

        today = date.today().isoformat()
        for task in tasks:
            if task["completed"]:
                status, tag = "Completed", "completed"
            elif task["deadline"] < today:
                status, tag = "Pending", "overdue"
            else:
                status, tag = "Pending", ""
            self.table.insert(
                "",
                "end",
                iid=str(task["id"]),
                values=(
                    "☑" if task["id"] in self.selected_task_ids else "☐",
                    task["title"], task["course"], task["deadline"],
                    task["priority"], status,
                ),
                tags=(tag,) if tag else (),
            )

        self.selection_count_var.set(f"Selected: {len(self.selected_task_ids)}")
        self._update_statistics(today)
        self._draw_priority_chart()
        self._update_upcoming(today)

    def _update_statistics(self, today):
        total = len(self.manager.tasks)
        completed = sum(task["completed"] for task in self.manager.tasks)
        overdue = sum(
            not task["completed"] and task["deadline"] < today
            for task in self.manager.tasks
        )
        self.stat_vars["total"].set(str(total))
        self.stat_vars["completed"].set(str(completed))
        self.stat_vars["pending"].set(str(total - completed))
        self.stat_vars["overdue"].set(str(overdue))

    def _draw_priority_chart(self):
        canvas = self.priority_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 220)
        rows = (
            ("High", self.COLORS["wine_light"]),
            ("Medium", "#C9839A"),
            ("Low", "#9DBFD0"),
        )
        counts = {
            priority: sum(
                task["priority"] == priority and not task["completed"]
                for task in self.manager.tasks
            )
            for priority, _color in rows
        }
        maximum = max(counts.values(), default=0) or 1
        bar_x = 72
        bar_width = max(width - bar_x - 42, 65)
        for index, (label, color) in enumerate(rows):
            y = 20 + index * 37
            canvas.create_text(
                2, y + 8, text=label, anchor="w", fill=self.COLORS["muted"],
                font=("Times New Roman", 9),
            )
            canvas.create_rectangle(
                bar_x, y, bar_x + bar_width, y + 17,
                fill="#F0E8E2", outline="",
            )
            filled = bar_width * counts[label] / maximum if counts[label] else 0
            if filled:
                canvas.create_rectangle(
                    bar_x, y, bar_x + filled, y + 17, fill=color, outline=""
                )
            canvas.create_text(
                bar_x + bar_width + 15, y + 8, text=str(counts[label]),
                anchor="center", fill=self.COLORS["wine"], font=("Times New Roman", 9, "bold"),
            )

    def _update_upcoming(self, today):
        for child in self.upcoming_list.winfo_children():
            child.destroy()

        pending = [task for task in self.manager.tasks if not task["completed"]]
        pending.sort(key=lambda task: task["deadline"])
        upcoming = pending[:4]

        if not upcoming:
            tk.Label(
                self.upcoming_list,
                text="No pending tasks yet.",
                bg=self.COLORS["cream"],
                fg=self.COLORS["muted"],
                font=("Times New Roman", 9),
            ).pack(anchor="w", padx=5, pady=8)
            return

        for task in upcoming:
            overdue = task["deadline"] < today
            row = tk.Frame(
                self.upcoming_list,
                bg=self.COLORS["pink_light"] if overdue else self.COLORS["blue_light"],
                padx=9,
                pady=8,
            )
            row.pack(fill="x", pady=4)
            tk.Label(
                row,
                text=task["title"],
                bg=row["bg"],
                fg=self.COLORS["text"],
                font=("Times New Roman", 9, "bold"),
                anchor="w",
            ).pack(fill="x")
            detail = f'{task["course"]}  ·  {task["deadline"]}'
            if overdue:
                detail += "  ·  Overdue"
            tk.Label(
                row,
                text=detail,
                bg=row["bg"],
                fg=self.COLORS["red"] if overdue else self.COLORS["muted"],
                font=("Times New Roman", 8),
                anchor="w",
            ).pack(fill="x", pady=(3, 0))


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

    image_path = Path(__file__).with_name("quadra_splash.png")
    try:
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        window.attributes("-fullscreen", True)
        window.configure(bg="#F8F5EC")
        resized_image = Image.open(image_path).convert("RGB").resize(
            (screen_width, screen_height), Image.Resampling.LANCZOS
        )
        splash_image = ImageTk.PhotoImage(resized_image, master=window)
        window.splash_image = splash_image
        tk.Label(window, image=splash_image, bd=0, bg="#F8F5EC").pack(
            fill="both", expand=True
        )
        window.deiconify()
        window.lift()
        window.focus_force()
        window.update_idletasks()
    except (tk.TclError, OSError) as error:
        print(f"Splash screen error: {type(error).__name__}: {error}")
        for child in window.winfo_children():
            child.destroy()
        window.overrideredirect(False)
        window.attributes("-fullscreen", False)
        StudentTaskTracker(window, manager)
        window.deiconify()
    else:
        def show_dashboard():
            for child in window.winfo_children():
                child.destroy()
            window.attributes("-fullscreen", False)
            StudentTaskTracker(window, manager)
            window.deiconify()

        window.after(1440, show_dashboard)

    window.mainloop()


if __name__ == "__main__":
    main()