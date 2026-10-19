import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from copy import deepcopy

from storage import load_tasks, save_tasks
from task_manager import TaskManager


def main():
    window = tk.Tk()
    window.title("Student Task Tracker")
    window.geometry("1050x650")
    window.minsize(850, 550)

    # Dosya okunamazsa uygulama kapanır.
    # Böylece bozuk dosyanın üzerine kayıt yapılmaz.
    try:
        manager = TaskManager(load_tasks())
    except (OSError, ValueError) as error:
        messagebox.showerror(
            "Loading Error",
            f"Görevler yüklenemedi:\n{error}\n\n"
            "Verileri korumak için uygulama kapanacak.",
            parent=window
        )
        window.destroy()
        return

    title_var = tk.StringVar()
    course_var = tk.StringVar()
    deadline_var = tk.StringVar()
    priority_var = tk.StringVar(value="Medium")
    search_var = tk.StringVar()
    status_var = tk.StringVar(value="All")
    summary_var = tk.StringVar()

    container = ttk.Frame(window, padding=20)
    container.pack(fill="both", expand=True)

    ttk.Label(
        container,
        text="Student Task Tracker",
        font=("Arial", 22, "bold")
    ).pack(anchor="w", pady=(0, 15))

    ttk.Label(
        container,
        textvariable=summary_var
    ).pack(anchor="w", pady=(0, 15))

    form = ttk.LabelFrame(
        container, text="Task Details", padding=12
    )
    form.pack(fill="x")

    fields = [
        ("Title", title_var),
        ("Course", course_var),
        ("Deadline (YYYY-MM-DD)", deadline_var)
    ]

    for column, (label, variable) in enumerate(fields):
        ttk.Label(form, text=label).grid(
            row=0, column=column, sticky="w", padx=5
        )
        ttk.Entry(form, textvariable=variable).grid(
            row=1, column=column,
            sticky="ew", padx=5, pady=5
        )
        form.columnconfigure(column, weight=1)

    ttk.Label(form, text="Priority").grid(
        row=0, column=3, sticky="w", padx=5
    )

    ttk.Combobox(
        form,
        textvariable=priority_var,
        values=TaskManager.PRIORITIES,
        state="readonly",
        width=12
    ).grid(row=1, column=3, padx=5, pady=5)

    buttons = ttk.Frame(container)
    buttons.pack(fill="x", pady=12)

    filters = ttk.Frame(container)
    filters.pack(fill="x", pady=(0, 12))

    ttk.Label(filters, text="Search:").pack(side="left")

    ttk.Entry(
        filters, textvariable=search_var, width=30
    ).pack(side="left", padx=8)

    ttk.Label(filters, text="Status:").pack(side="left")

    ttk.Combobox(
        filters,
        textvariable=status_var,
        values=("All", "Pending", "Completed"),
        state="readonly",
        width=14
    ).pack(side="left", padx=8)

    table_frame = ttk.Frame(container)
    table_frame.pack(fill="both", expand=True)

    columns = ("title", "course", "deadline", "priority", "status")

    table = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings",
        selectmode="browse"
    )

    for column in columns:
        table.heading(column, text=column.title())
        table.column(column, width=130, minwidth=90)

    table.column("title", width=280)

    scrollbar = ttk.Scrollbar(
        table_frame, orient="vertical", command=table.yview
    )
    table.configure(yscrollcommand=scrollbar.set)

    table.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    table.tag_configure("overdue", foreground="#c62828")
    table.tag_configure("completed", foreground="#287d3c")

    def refresh():
        table.delete(*table.get_children())

        query = search_var.get().strip().casefold()
        selected_status = status_var.get()
        today = date.today().isoformat()

        for task in manager.tasks:
            if query not in task["title"].casefold():
                continue

            if selected_status == "Pending" and task["completed"]:
                continue

            if selected_status == "Completed" and not task["completed"]:
                continue

            tag = ""
            if task["completed"]:
                tag = "completed"
            elif task["deadline"] < today:
                tag = "overdue"

            table.insert(
                "",
                "end",
                iid=str(task["id"]),
                values=(
                    task["title"],
                    task["course"],
                    task["deadline"],
                    task["priority"],
                    "Completed" if task["completed"] else "Pending"
                ),
                tags=(tag,) if tag else ()
            )

        total = len(manager.tasks)
        completed = sum(t["completed"] for t in manager.tasks)
        percentage = completed / total * 100 if total else 0

        summary_var.set(
            f"Total: {total}    Completed: {completed}    "
            f"Pending: {total - completed}    "
            f"Progress: {percentage:.0f}%"
        )

    def clear_form():
        title_var.set("")
        course_var.set("")
        deadline_var.set("")
        priority_var.set("Medium")
        table.selection_remove(*table.selection())

    def selected_id():
        selection = table.selection()
        if not selection:
            raise ValueError("Önce listeden bir görev seçin.")
        return int(selection[0])

    def form_values():
        return (
            title_var.get(),
            course_var.get(),
            deadline_var.get(),
            priority_var.get()
        )

    def perform_action(action):
        previous_tasks = deepcopy(manager.tasks)

        try:
            action()
            save_tasks(manager.tasks)
        except (ValueError, OSError) as error:
            # Kayıt başarısızsa bellekteki değişikliği geri al.
            manager.tasks = previous_tasks
            messagebox.showerror("Error", str(error), parent=window)
            return

        refresh()
        clear_form()

    def add_task():
        perform_action(lambda: manager.add_task(*form_values()))

    def update_task():
        perform_action(
            lambda: manager.edit_task(selected_id(), *form_values())
        )

    def delete_task():
        try:
            task_id = selected_id()
        except ValueError as error:
            messagebox.showwarning("Selection", str(error), parent=window)
            return

        if messagebox.askyesno(
            "Delete Task",
            "Seçili görev silinsin mi?",
            parent=window
        ):
            perform_action(lambda: manager.delete_task(task_id))

    def toggle_task():
        perform_action(lambda: manager.toggle_completed(selected_id()))

    def fill_form(event):
        if not table.selection():
            return

        task = manager.find_task(selected_id())
        title_var.set(task["title"])
        course_var.set(task["course"])
        deadline_var.set(task["deadline"])
        priority_var.set(task["priority"])

    actions = [
        ("Add Task", add_task),
        ("Update Task", update_task),
        ("Delete Task", delete_task),
        ("Toggle Completed", toggle_task),
        ("Clear", clear_form)
    ]

    for label, command in actions:
        ttk.Button(
            buttons, text=label, command=command
        ).pack(side="left", padx=(0, 8))

    table.bind("<<TreeviewSelect>>", fill_form)
    search_var.trace_add("write", lambda *args: refresh())
    status_var.trace_add("write", lambda *args: refresh())

    refresh()
    window.mainloop()


if __name__ == "__main__":
    main()
    