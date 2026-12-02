import tkinter as tk
from tkinter import ttk, messagebox
from copy import deepcopy
from datetime import date
import re
from pathlib import Path
from PIL import Image, ImageTk

from storage import load_tasks, save_tasks
from task_manager import TaskManager


class StudentTaskTracker:
    COLORS = {
        "wine": "#64263B",
        "wine_light": "#7A354C",
        "beige": "#F3EADF",
        "cream": "#FFFBF5",
        "pink": "#EBC6CF",
        "pink_light": "#F8E9EC",
        "blue": "#D8E9F2",
        "blue_light": "#EEF5F8",
        "lavender": "#E9E0F3",
        "text": "#382C31",
        "muted": "#786D70",
        "border": "#E2D5CA",
        "red": "#A13E4C",
        "green": "#547B69",
    }

    DARK_COLORS = {
        "wine": "#21151C",
        "wine_light": "#39232F",
        "beige": "#171318",
        "cream": "#241C23",
        "pink": "#563342",
        "pink_light": "#3A2630",
        "blue": "#293A46",
        "blue_light": "#26333A",
        "lavender": "#342A3C",
        "text": "#F3EAF0",
        "muted": "#B9AAB2",
        "border": "#493640",
        "red": "#E18A98",
        "green": "#8DB8A0",
    }

    def __init__(self, window, manager):
        self.window = window
        self.manager = manager
        self.dark_mode = False

        self.window.title("QUADRA | Student Task Tracker")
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

    def _configure_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background=self.COLORS["beige"])
        style.configure(
            "TLabel",
            background=self.COLORS["beige"],
            foreground=self.COLORS["text"],
            font=("Times New Roman", 10),
        )
        style.configure("Card.TFrame", background=self.COLORS["cream"])
        style.configure(
            "Card.TLabel", background=self.COLORS["cream"], foreground=self.COLORS["text"]
        )
        style.configure(
            "CardTitle.TLabel",
            background=self.COLORS["cream"],
            foreground=self.COLORS["wine"],
            font=("Times New Roman", 11, "bold"),
        )
        style.configure(
            "Treeview",
            background=self.COLORS["cream"],
            fieldbackground=self.COLORS["cream"],
            foreground=self.COLORS["text"],
            rowheight=30,
            borderwidth=0,
            font=("Times New Roman", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=self.COLORS["pink"],
            foreground=self.COLORS["wine"],
            font=("Times New Roman", 9, "bold"),
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", self.COLORS["wine_light"])],
            foreground=[("selected", "white")],
        )
        style.map(
            "Treeview.Heading",
            background=[("active", self.COLORS["blue"])],
        )
        style.configure(
            "TEntry",
            padding=5,
            fieldbackground=self.COLORS["cream"],
            font=("Times New Roman", 10),
        )
        style.configure(
            "TCombobox",
            padding=4,
            fieldbackground=self.COLORS["cream"],
            font=("Times New Roman", 10),
        )
        style.configure(
            "Soft.TButton",
            padding=(9, 6),
            background=self.COLORS["pink"],
            foreground=self.COLORS["wine"],
            bordercolor=self.COLORS["border"],
            font=("Times New Roman", 10),
        )
        style.map("Soft.TButton", background=[("active", self.COLORS["blue"])])
        style.configure(
            "Blue.TButton",
            padding=(9, 6),
            background=self.COLORS["blue"],
            foreground=self.COLORS["wine"],
            bordercolor=self.COLORS["border"],
            font=("Times New Roman", 10),
        )
        style.map("Blue.TButton", background=[("active", "#C5DCE8")])

    def toggle_theme(self):
        """Switch between the original light theme and the dark theme."""
        old_colors = self.COLORS
        self.dark_mode = not self.dark_mode
        self.COLORS = self.DARK_COLORS.copy() if self.dark_mode else {
            "wine": "#64263B",
            "wine_light": "#7A354C",
            "beige": "#F3EADF",
            "cream": "#FFFBF5",
            "pink": "#EBC6CF",
            "pink_light": "#F8E9EC",
            "blue": "#D8E9F2",
            "blue_light": "#EEF5F8",
            "lavender": "#E9E0F3",
            "text": "#382C31",
            "muted": "#786D70",
            "border": "#E2D5CA",
            "red": "#A13E4C",
            "green": "#547B69",
        }

        # Also update the few decorative colors that are defined directly
        # in the widgets rather than in the COLORS dictionary.
        light_extra = {
            "#F0DDE2": "#E4C8D0",
            "#D9A6B3": "#49313B",
            "#E3BBC3": "#44313A",
            "#EBD1CD": "#403039",
            "#F2E5D6": "#3B3032",
            "#526D78": "#B6CBD4",
            "#F0E8E2": "#352A30",
            "#C9839A": "#A85D75",
            "#9DBFD0": "#64869A",
            "#C5DCE8": "#45606D",
        }
        dark_extra = {value: key for key, value in light_extra.items()}
        color_map = {}
        for key, old_value in old_colors.items():
            color_map[old_value] = self.COLORS[key]
        color_map.update(dark_extra if self.dark_mode else light_extra)

        def recolor(widget):
            options = {}
            for option in (
                "background", "bg", "foreground", "fg",
                "activebackground", "activeforeground",
                "highlightbackground", "highlightcolor",
                "insertbackground", "selectbackground", "selectforeground",
            ):
                try:
                    current = widget.cget(option)
                    if current in color_map:
                        options[option] = color_map[current]
                except (tk.TclError, TypeError):
                    pass
            if options:
                try:
                    widget.configure(**options)
                except tk.TclError:
                    pass
            for child in widget.winfo_children():
                recolor(child)

        recolor(self.window)
        self.window.configure(bg=self.COLORS["beige"])
        self._configure_style()

        # Refresh the table's status colors and redraw the chart.
        self.table.tag_configure(
            "overdue",
            background=self.COLORS["pink_light"],
            foreground=self.COLORS["wine"],
        )
        self.table.tag_configure(
            "completed",
            background=self.COLORS["blue_light"],
            foreground="#B6CBD4" if self.dark_mode else "#526D78",
        )
        self.theme_button.configure(
            text="☀ Light Mode" if self.dark_mode else "🌙 Dark Mode"
        )
        self._draw_priority_chart()
        self._update_upcoming(date.today().isoformat())

    def _build_interface(self):
        shell = tk.Frame(self.window, bg=self.COLORS["beige"])
        shell.pack(fill="both", expand=True)

        self._build_sidebar(shell)

        content = tk.Frame(shell, bg=self.COLORS["beige"], padx=24, pady=20)
        content.pack(side="left", fill="both", expand=True)

        self._build_header(content)
        self._build_stat_cards(content)
        self._build_filters(content)
        self._build_main_panels(content)

    def _build_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg=self.COLORS["wine"], width=190)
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
        tk.Label(
            left,
            text="My Dashboard",
            bg=self.COLORS["beige"],
            fg=self.COLORS["wine"],
            font=("Cooper Black", 21),
        ).pack(anchor="w")
        tk.Label(
            left,
            text="Your assignments at a glance",
            bg=self.COLORS["beige"],
            fg=self.COLORS["muted"],
            font=("Times New Roman", 10),
        ).pack(anchor="w", pady=(3, 0))

        self.theme_button = ttk.Button(
            header,
            text="🌙 Dark Mode",
            style="Soft.TButton",
            command=self.toggle_theme,
        )
        self.theme_button.pack(side="right", padx=(0, 12), pady=3)

        tk.Label(
            header,
            text=date.today().strftime("%d %b %Y"),
            bg=self.COLORS["beige"],
            fg=self.COLORS["muted"],
            font=("Times New Roman", 10),
        ).pack(side="right", anchor="n", pady=5)

    def _build_stat_cards(self, parent):
        cards = tk.Frame(parent, bg=self.COLORS["beige"])
        cards.pack(fill="x", pady=(0, 15))
        for column in range(4):
            cards.grid_columnconfigure(column, weight=1, uniform="stat")

        info = (
            ("total", "Total tasks", "#D9A6B3"),
            ("completed", "Completed", "#E3BBC3"),
            ("pending", "Pending", "#EBD1CD"),
            ("overdue", "Overdue", "#F2E5D6"),
        )
        for column, (key, label, color) in enumerate(info):
            card = tk.Frame(cards, bg=color, padx=14, pady=12)
            card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 9, 0))
            tk.Label(
                card,
                text=label,
                bg=color,
                fg=self.COLORS["wine"],
                font=("Times New Roman", 9, "bold"),
            ).pack(anchor="w")
            tk.Label(
                card,
                textvariable=self.stat_vars[key],
                bg=color,
                fg=self.COLORS["wine"],
                font=("Times New Roman", 22, "bold"),
            ).pack(anchor="w", pady=(4, 0))

    def _build_filters(self, parent):
        filters = tk.Frame(parent, bg=self.COLORS["beige"])
        filters.pack(fill="x", pady=(0, 12))

        self.search_entry = ttk.Entry(filters, textvariable=self.search_var, width=22)
        self.search_entry.pack(side="left", padx=(0, 8))
        self.search_entry.insert(0, "Search tasks")
        self.search_entry.bind("<FocusIn>", self._clear_search_hint)
        self.search_entry.bind("<FocusOut>", self._restore_search_hint)
        self.search_var.trace_add("write", lambda *_: self.refresh())

        self.course_filter = ttk.Combobox(
            filters,
            textvariable=self.course_filter_var,
            values=("All courses",),
            state="readonly",
            width=15,
        )
        self.course_filter.pack(side="left", padx=(0, 8))
        self.course_filter.bind("<<ComboboxSelected>>", lambda _event: self.refresh())

        self.status_filter = ttk.Combobox(
            filters,
            textvariable=self.status_var,
            values=("All", "Pending", "Completed"),
            state="readonly",
            width=12,
        )
        self.status_filter.pack(side="left", padx=(0, 8))
        self.status_filter.bind("<<ComboboxSelected>>", lambda _event: self.refresh())

        self.sort_filter = ttk.Combobox(
            filters,
            textvariable=self.sort_var,
            values=("Deadline", "Priority"),
            state="readonly",
            width=12,
        )
        self.sort_filter.pack(side="left")
        self.sort_filter.bind("<<ComboboxSelected>>", lambda _event: self.refresh())

        ttk.Button(
            filters,
            text="+  Add task",
            style="Soft.TButton",
            command=self.add_task_dialog,
        ).pack(side="right")

    def _clear_search_hint(self, _event=None):
        if self.search_entry.get() == "Search tasks":
            self.search_entry.delete(0, "end")

    def _restore_search_hint(self, _event=None):
        if not self.search_entry.get():
            self.search_entry.insert(0, "Search tasks")

    def _build_main_panels(self, parent):
        body = tk.Frame(parent, bg=self.COLORS["beige"])
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3, uniform="panel")
        body.grid_columnconfigure(1, weight=2, uniform="panel")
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

        columns = ("select", "title", "course", "deadline", "priority", "status")
        self.table = ttk.Treeview(
            table_frame, columns=columns, show="headings", selectmode="none"
        )
        self.table.heading("select", text="")
        for key, label, width, anchor in (
            ("select", "", 36, "center"),
            ("title", "Task", 155, "w"),
            ("course", "Course", 70, "w"),
            ("deadline", "Deadline", 88, "center"),
            ("priority", "Priority", 60, "center"),
            ("status", "Status", 70, "center"),
        ):
            self.table.heading(key, text=label)
            self.table.column(key, width=width, minwidth=55, anchor=anchor)

        self.table.tag_configure(
            "overdue", background=self.COLORS["pink_light"], foreground=self.COLORS["wine"]
        )
        self.table.tag_configure(
            "completed", background=self.COLORS["blue_light"], foreground="#526D78"
        )
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.grid(row=0, column=0, sticky="nsew")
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
        side.grid_rowconfigure(1, weight=1)
        side.grid_columnconfigure(0, weight=1)

        priority_card = tk.Frame(
            side,
            bg=self.COLORS["cream"],
            highlightbackground=self.COLORS["border"],
            highlightthickness=1,
        )
        priority_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        tk.Label(
            priority_card,
            text="Priority Overview",
            bg=self.COLORS["cream"],
            fg=self.COLORS["wine"],
            font=("Times New Roman", 11, "bold"),
        ).pack(anchor="w", padx=13, pady=(11, 2))
        self.priority_canvas = tk.Canvas(
            priority_card,
            height=135,
            bg=self.COLORS["cream"],
            highlightthickness=0,
        )
        self.priority_canvas.pack(fill="x", padx=10, pady=(1, 10))
        self.priority_canvas.bind("<Configure>", lambda _event: self._draw_priority_chart())

        upcoming_card = tk.Frame(
            side,
            bg=self.COLORS["cream"],
            highlightbackground=self.COLORS["border"],
            highlightthickness=1,
        )
        upcoming_card.grid(row=1, column=0, sticky="nsew")
        tk.Label(
            upcoming_card,
            text="Upcoming Deadlines",
            bg=self.COLORS["cream"],
            fg=self.COLORS["wine"],
            font=("Times New Roman", 11, "bold"),
        ).pack(anchor="w", padx=13, pady=(11, 7))
        self.upcoming_list = tk.Frame(upcoming_card, bg=self.COLORS["cream"])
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
        row_id = self.table.identify_row(event.y)
        column = self.table.identify_column(event.x)
        if row_id and column == "#1":
            task_id = int(row_id)
            if task_id in self.selected_task_ids:
                self.selected_task_ids.remove(task_id)
            else:
                self.selected_task_ids.add(task_id)
            self.refresh()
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
        else:
            self._multi_edit_dialog(tasks)

    def _multi_edit_dialog(self, tasks):
        dialog = tk.Toplevel(self.window)
        dialog.title(f"Edit {len(tasks)} tasks")
        dialog.geometry("820x560")
        dialog.minsize(700, 400)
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
        canvas = tk.Canvas(container, bg=self.COLORS["beige"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        rows_frame = tk.Frame(canvas, bg=self.COLORS["beige"])
        rows_frame.bind(
            "<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas_window = canvas.create_window((0, 0), window=rows_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.bind(
            "<Configure>", lambda event: canvas.itemconfigure(canvas_window, width=event.width)
        )
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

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
                "title": tk.StringVar(value=task["title"]),
                "course": tk.StringVar(value=task["course"]),
                "deadline": tk.StringVar(value=task["deadline"]),
                "priority": tk.StringVar(value=task["priority"]),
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
                    widget = ttk.Entry(card, textvariable=values[key], width=width)
                widget.grid(row=2, column=column, sticky="ew", padx=(0, 6))
                if key == "deadline":
                    self._bind_date_autofill(widget, values[key])
                card.grid_columnconfigure(column, weight=1)
            editors.append((task["id"], values))

        def save_all():
            def update_tasks():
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

    def _bind_date_autofill(self, entry, variable):
        def format_date(_event=None):
            raw = entry.get()
            cursor = entry.index(tk.INSERT)
            digits_before_cursor = len(re.sub(r"\D", "", raw[:cursor]))
            digits = re.sub(r"\D", "", raw)[:8]
            if len(digits) > 6:
                formatted = digits[:4] + "-" + digits[4:6] + "-" + digits[6:]
            elif len(digits) > 4:
                formatted = digits[:4] + "-" + digits[4:]
            else:
                formatted = digits
            new_cursor = digits_before_cursor
            if digits_before_cursor > 4:
                new_cursor += 1
            if digits_before_cursor > 6:
                new_cursor += 1
            if variable.get() != formatted:
                variable.set(formatted)
                entry.icursor(min(new_cursor, len(formatted)))

        entry.bind("<KeyRelease>", format_date)
        entry.bind("<<Paste>>", format_date, add="+")

    def _task_dialog(self, task=None):
        editing = task is not None
        dialog = tk.Toplevel(self.window)
        dialog.title("Edit task" if editing else "Add task")
        dialog.resizable(False, False)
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

    def delete_selected(self):
        try:
            task_ids = self._selected_ids()
            tasks = [self.manager.find_task(task_id) for task_id in task_ids]
        except ValueError as error:
            messagebox.showwarning("Selection", str(error), parent=self.window)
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
            ("Medium", "#A85D75" if self.dark_mode else "#C9839A"),
            ("Low", "#64869A" if self.dark_mode else "#9DBFD0"),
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
                fill="#352A30" if self.dark_mode else "#F0E8E2", outline="",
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
    try:
        manager = TaskManager(load_tasks())
    except (OSError, ValueError) as error:
        messagebox.showerror(
            "Loading Error",
            f"Could not load tasks:\n{error}\n\n"
            "The application will close to protect your data.",
            parent=window,
        )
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
            window.overrideredirect(False)
            window.attributes("-fullscreen", False)
            StudentTaskTracker(window, manager)
            window.deiconify()

        window.after(1440, show_dashboard)

    window.mainloop()


if __name__ == "__main__":
    main()
