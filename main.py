
import tkinter as tk
from tkinter import ttk, messagebox
import json
from pathlib import Path
from task_manager import TaskManager


# ---------- COLORS ----------
BG = "#642D3D"          # Bordo arka plan
CARD = "#F3E7D3"        # Bej paneller ve kutucuklar
PURPLE = "#A65D70"      # Gül kurusu butonlar
PURPLE_DARK = "#78394B" # Koyu bordo
PINK = "#E8D2C3"        # Pudra-bej
TEXT = "#000000"        # Siyah yazılar
MUTED = "#000000"       # Siyah yardımcı yazılar
GREEN = "#E7D5BC"       # Bej tamamlama butonu
RED = "#E7D5BC"         # Bej silme butonu
BORDER = "#D9C4AD"      # Bej kenarlıklar

FILENAME = Path(__file__).with_name("tasks.json")


def load_tasks():
    if not FILENAME.exists():
        return []

    with FILENAME.open("r", encoding="utf-8") as file:
        tasks = json.load(file)

    if not isinstance(tasks, list):
        raise ValueError("tasks.json bir liste içermeli.")

    return tasks


def save_tasks(manager):
    with FILENAME.open("w", encoding="utf-8") as file:
        json.dump(
            manager.tasks,
            file,
            ensure_ascii=False,
            indent=4
        )


class TaskInterface:
    def __init__(self, manager):
        self.manager = manager
        self.selected_task_id = None

        self.root = tk.Tk()
        self.root.title("Bloom | Task Planner")
        self.root.geometry("1100x720")
        self.root.minsize(900, 620)
        self.root.configure(bg=BG)

        self.setup_styles()
        self.create_widgets()
        self.refresh_tasks()

    def setup_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=CARD,
            foreground=TEXT,
            fieldbackground=CARD,
            rowheight=38,
            borderwidth=0,
            font=("Segoe UI", 10)
        )

        style.configure(
            "Treeview.Heading",
            background="#E7D5BC",
            foreground=TEXT,
            font=("Segoe UI", 10, "bold"),
            padding=10,
            relief="flat"
        )

        style.map(
            "Treeview",
            background=[("selected", "#D8B9B0")],
            foreground=[("selected", "#000000")]
        )

        style.configure(
            "TCombobox",
            padding=8,
            fieldbackground="#FAF3E8",
            background="#FAF3E8",
            foreground=TEXT
        )

        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#FAF3E8")],
            foreground=[("readonly", "#000000")]
        )

        style.configure(
            "Vertical.TScrollbar",
            background="#E7D5BC",
            troughcolor=CARD,
            borderwidth=0,
            arrowsize=12
        )

    def create_widgets(self):
        # ---------- HEADER ----------
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=30, pady=(24, 15))

        tk.Label(
            header,
            text="bloom.",
            font=("Segoe UI", 29, "bold"),
            fg="#F3E7D3",
            bg=BG
        ).pack(side="left")

        tk.Label(
            header,
            text="YOUR LITTLE SPACE TO GET THINGS DONE  ✿",
            font=("Segoe UI", 9, "bold"),
            fg="#FFFFFF",
            bg=BG
        ).pack(side="left", padx=18, pady=(12, 0))

        # ---------- STATISTICS ----------
        summary = tk.Frame(self.root, bg=BG)
        summary.pack(fill="x", padx=30, pady=(0, 18))

        self.total_value = self.create_stat_card(
            summary, "TOTAL TASKS", "0"
        )
        self.pending_value = self.create_stat_card(
            summary, "IN PROGRESS", "0"
        )
        self.completed_value = self.create_stat_card(
            summary, "COMPLETED", "0"
        )

        # ---------- MAIN CONTENT ----------
        content = tk.Frame(self.root, bg=BG)
        content.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=(0, 15)
        )

        # ---------- LEFT FORM PANEL ----------
        form_card = tk.Frame(
            content,
            bg=CARD,
            highlightbackground=BORDER,
            highlightthickness=1,
            width=300
        )
        form_card.pack(side="left", fill="y", padx=(0, 18))
        form_card.pack_propagate(False)

        tk.Label(
            form_card,
            text="Create a task ✨",
            font=("Segoe UI", 17, "bold"),
            fg=TEXT,
            bg=CARD
        ).pack(anchor="w", padx=20, pady=(22, 4))

        tk.Label(
            form_card,
            text="Small steps make big progress.",
            font=("Segoe UI", 9),
            fg=MUTED,
            bg=CARD
        ).pack(anchor="w", padx=20, pady=(0, 20))

        self.title_entry = self.create_input(
            form_card, "TASK NAME", "What do you need to do?"
        )
        self.course_entry = self.create_input(
            form_card, "COURSE", "e.g. Computer Science"
        )
        self.deadline_entry = self.create_input(
            form_card, "DEADLINE", "YYYY-MM-DD"
        )

        tk.Label(
            form_card,
            text="PRIORITY",
            font=("Segoe UI", 9, "bold"),
            fg=MUTED,
            bg=CARD
        ).pack(anchor="w", padx=20, pady=(3, 6))

        self.priority_box = ttk.Combobox(
            form_card,
            values=TaskManager.PRIORITIES,
            state="readonly",
            font=("Segoe UI", 10)
        )
        self.priority_box.set("Medium")
        self.priority_box.pack(
            fill="x", padx=20, pady=(0, 18), ipady=3
        )

        self.add_button = tk.Button(
            form_card,
            text="＋   Add new task",
            command=self.add_task,
            bg=PURPLE,
            fg="#FFFFFF",
            activebackground=PURPLE_DARK,
            activeforeground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            pady=11,
            bd=0
        )
        self.add_button.pack(fill="x", padx=20, pady=(0, 9))

        tk.Button(
            form_card,
            text="Update selected task",
            command=self.edit_task,
            bg="#E7D5BC",
            fg="#000000",
            activebackground="#D9C4AD",
            activeforeground="#000000",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            pady=10,
            bd=0
        ).pack(fill="x", padx=20, pady=4)

        tk.Button(
            form_card,
            text="Clear fields",
            command=self.clear_fields,
            bg=CARD,
            fg="#000000",
            activebackground="#E7D5BC",
            activeforeground="#000000",
            font=("Segoe UI", 9),
            relief="flat",
            cursor="hand2",
            pady=7,
            bd=0
        ).pack(fill="x", padx=20, pady=(3, 10))

        # ---------- RIGHT TASK PANEL ----------
        task_card = tk.Frame(
            content,
            bg=CARD,
            highlightbackground=BORDER,
            highlightthickness=1
        )
        task_card.pack(side="left", fill="both", expand=True)

        top = tk.Frame(task_card, bg=CARD)
        top.pack(fill="x", padx=20, pady=(22, 15))

        tk.Label(
            top,
            text="My tasks",
            font=("Segoe UI", 18, "bold"),
            fg=TEXT,
            bg=CARD
        ).pack(anchor="w")

        tk.Label(
            top,
            text="Select a task to edit, complete or delete it.",
            font=("Segoe UI", 9),
            fg=MUTED,
            bg=CARD
        ).pack(anchor="w", pady=(4, 0))

        # ---------- TASK TABLE ----------
        table_frame = tk.Frame(task_card, bg=CARD)
        table_frame.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=(0, 10)
        )

        columns = (
            "id", "title", "course",
            "deadline", "priority", "status"
        )

        self.table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        headings = {
            "id": "ID",
            "title": "TASK",
            "course": "COURSE",
            "deadline": "DEADLINE",
            "priority": "PRIORITY",
            "status": "STATUS"
        }

        widths = {
            "id": 38,
            "title": 155,
            "course": 110,
            "deadline": 105,
            "priority": 80,
            "status": 95
        }

        for column in columns:
            self.table.heading(
                column,
                text=headings[column]
            )
            self.table.column(
                column,
                width=widths[column],
                minwidth=35,
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.table.yview,
            style="Vertical.TScrollbar"
        )
        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.table.tag_configure(
            "completed",
            foreground="#000000"
        )
        self.table.tag_configure(
            "pending",
            foreground="#000000"
        )

        self.table.bind(
            "<<TreeviewSelect>>",
            self.select_task
        )

        # ---------- ACTION BUTTONS ----------
        actions = tk.Frame(task_card, bg=CARD)
        actions.pack(fill="x", padx=15, pady=(0, 15))

        tk.Button(
            actions,
            text="✓  Mark complete",
            command=self.toggle_completed,
            bg=GREEN,
            fg="#000000",
            activebackground="#D9C4AD",
            activeforeground="#000000",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=9,
            bd=0
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            actions,
            text="Delete task",
            command=self.delete_task,
            bg=RED,
            fg="#000000",
            activebackground="#D9C4AD",
            activeforeground="#000000",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=9,
            bd=0
        ).pack(side="left")

        # ---------- STATUS BAR ----------
        self.status_label = tk.Label(
            self.root,
            text="  Ready when you are ♡",
            bg="#E7D5BC",
            fg="#000000",
            font=("Segoe UI", 9),
            anchor="w",
            padx=25,
            pady=9
        )
        self.status_label.pack(fill="x", side="bottom")

    def create_stat_card(self, parent, label, value):
        card = tk.Frame(
            parent,
            bg=CARD,
            padx=18,
            pady=12,
            highlightbackground=BORDER,
            highlightthickness=1
        )
        card.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 12)
        )

        tk.Label(
            card,
            text=label,
            font=("Segoe UI", 9, "bold"),
            fg="#000000",
            bg=CARD
        ).pack(anchor="w")

        value_label = tk.Label(
            card,
            text=value,
            font=("Segoe UI", 23, "bold"),
            fg="#000000",
            bg=CARD
        )
        value_label.pack(anchor="w", pady=(3, 0))

        return value_label

    def create_input(self, parent, label, placeholder):
        tk.Label(
            parent,
            text=label,
            font=("Segoe UI", 9, "bold"),
            fg="#000000",
            bg=CARD
        ).pack(anchor="w", padx=20, pady=(0, 6))

        entry = tk.Entry(
            parent,
            font=("Segoe UI", 10),
            bg="#FAF3E8",
            fg="#000000",
            insertbackground="#000000",
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=PURPLE
        )
        entry.pack(
            fill="x",
            padx=20,
            ipady=9,
            pady=(0, 15)
        )

        entry.insert(0, placeholder)
        entry.config(fg="#000000")

        def on_focus_in(event):
            if entry.get() == placeholder:
                entry.delete(0, tk.END)
                entry.config(fg="#000000")

        def on_focus_out(event):
            if not entry.get():
                entry.insert(0, placeholder)
                entry.config(fg="#000000")

        entry.bind("<FocusIn>", on_focus_in)
        entry.bind("<FocusOut>", on_focus_out)

        return entry

    def get_entry_value(self, entry, placeholder):
        value = entry.get()
        if value == placeholder:
            return ""
        return value

    def get_form_data(self):
        title = self.get_entry_value(
            self.title_entry,
            "What do you need to do?"
        )
        course = self.get_entry_value(
            self.course_entry,
            "e.g. Computer Science"
        )
        deadline = self.get_entry_value(
            self.deadline_entry,
            "YYYY-MM-DD"
        )
        priority = self.priority_box.get()

        self.manager.validate_task(title, deadline, priority)

        return title, course, deadline, priority

    def refresh_tasks(self):
        for item in self.table.get_children():
            self.table.delete(item)

        for task in self.manager.tasks:
            completed = task["completed"]
            status = "✓ Done" if completed else "○ Pending"
            tag = "completed" if completed else "pending"

            self.table.insert(
                "",
                "end",
                iid=str(task["id"]),
                values=(
                    task["id"],
                    task["title"],
                    task["course"],
                    task["deadline"],
                    task["priority"],
                    status
                ),
                tags=(tag,)
            )

        total = len(self.manager.tasks)
        completed_count = sum(
            1 for task in self.manager.tasks
            if task["completed"]
        )
        pending_count = total - completed_count

        self.total_value.config(text=str(total))
        self.pending_value.config(text=str(pending_count))
        self.completed_value.config(text=str(completed_count))

        self.status_label.config(
            text=f"  You have {pending_count} tasks left to bloom.  ♡"
        )

    def select_task(self, event=None):
        selection = self.table.selection()
        if not selection:
            return

        task_id = int(selection[0])

        try:
            task = self.manager.find_task(task_id)
        except ValueError:
            return

        self.selected_task_id = task_id

        self.set_entry(
            self.title_entry,
            task["title"]
        )
        self.set_entry(
            self.course_entry,
            task["course"]
        )
        self.set_entry(
            self.deadline_entry,
            task["deadline"]
        )
        self.priority_box.set(task["priority"])

    def set_entry(self, entry, value):
        entry.delete(0, tk.END)
        entry.insert(0, value)
        entry.config(fg="#000000")

    def add_task(self):
        try:
            title, course, deadline, priority = self.get_form_data()
            self.manager.add_task(
                title, course, deadline, priority
            )
            save_tasks(self.manager)
            self.refresh_tasks()
            self.clear_fields()

        except (ValueError, OSError) as error:
            messagebox.showerror(
                "Hata",
                str(error),
                parent=self.root
            )

    def edit_task(self):
        if self.selected_task_id is None:
            messagebox.showwarning(
                "Görev seç",
                "Lütfen listeden düzenlemek istediğin görevi seç.",
                parent=self.root
            )
            return

        try:
            title, course, deadline, priority = self.get_form_data()

            self.manager.edit_task(
                self.selected_task_id,
                title,
                course,
                deadline,
                priority
            )

            save_tasks(self.manager)
            self.refresh_tasks()
            self.clear_fields()

        except (ValueError, OSError) as error:
            messagebox.showerror(
                "Hata",
                str(error),
                parent=self.root
            )

    def delete_task(self):
        if self.selected_task_id is None:
            messagebox.showwarning(
                "Görev seç",
                "Lütfen silmek istediğin görevi seç.",
                parent=self.root
            )
            return

        if not messagebox.askyesno(
            "Görevi sil",
            "Bu görevi silmek istediğine emin misin?",
            parent=self.root
        ):
            return

        try:
            self.manager.delete_task(self.selected_task_id)
            save_tasks(self.manager)
            self.refresh_tasks()
            self.clear_fields()

        except (ValueError, OSError) as error:
            messagebox.showerror(
                "Hata",
                str(error),
                parent=self.root
            )

    def toggle_completed(self):
        if self.selected_task_id is None:
            messagebox.showwarning(
                "Görev seç",
                "Lütfen önce bir görev seç.",
                parent=self.root
            )
            return

        try:
            self.manager.toggle_completed(self.selected_task_id)
            save_tasks(self.manager)
            self.refresh_tasks()
            self.clear_fields()

        except (ValueError, OSError) as error:
            messagebox.showerror(
                "Hata",
                str(error),
                parent=self.root
            )

    def clear_fields(self):
        placeholders = (
            (self.title_entry, "What do you need to do?"),
            (self.course_entry, "e.g. Computer Science"),
            (self.deadline_entry, "YYYY-MM-DD")
        )

        for entry, placeholder in placeholders:
            entry.delete(0, tk.END)
            entry.insert(0, placeholder)
            entry.config(fg="#000000")

        self.priority_box.set("Medium")
        self.selected_task_id = None

        for item in self.table.selection():
            self.table.selection_remove(item)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    try:
        manager = TaskManager(load_tasks())
        app = TaskInterface(manager)
        app.run()

    except (ValueError, OSError, json.JSONDecodeError) as error:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Başlangıç hatası",
            str(error),
            parent=root
        )
        root.destroy()
