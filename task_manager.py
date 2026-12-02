from datetime import datetime


class TaskManager:
    PRIORITIES = ("High", "Medium", "Low")

    def __init__(self, tasks=None):
        self.tasks = []

        for task in tasks if tasks is not None else []:
            if not isinstance(task, dict):
                raise ValueError("The file contains an invalid task record.")

            required = {
                "id", "title", "course",
                "deadline", "priority", "completed"
            }

            if not required.issubset(task):
                raise ValueError("A task record is missing required fields.")

            if type(task["id"]) is not int or task["id"] < 1:
                raise ValueError("Invalid task ID.")

            if any(t["id"] == task["id"] for t in self.tasks):
                raise ValueError("Duplicate task ID.")

            if not isinstance(task["course"], str):
                raise ValueError("Course name must be text.")

            if type(task["completed"]) is not bool:
                raise ValueError("Invalid task completion status.")

            self.validate_task(
                task["title"], task["deadline"], task["priority"]
            )
            self.tasks.append(task.copy())

    def validate_task(self, title, deadline, priority):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Task title cannot be empty.")

        if not isinstance(deadline, str):
            raise ValueError("The deadline must be entered as text.")

        deadline = deadline.strip()

        try:
            parsed_date = datetime.strptime(deadline, "%Y-%m-%d")
        except ValueError:
            raise ValueError(
                "Enter a valid date. Example: 2026-11-10"
            ) from None

        if parsed_date.strftime("%Y-%m-%d") != deadline:
            raise ValueError("Date must use the YYYY-MM-DD format.")

        if priority not in self.PRIORITIES:
            raise ValueError("Priority must be High, Medium, or Low.")

    def find_task(self, task_id):
        for task in self.tasks:
            if task["id"] == task_id:
                return task

        raise ValueError("Task not found.")

    def add_task(self, title, course, deadline, priority="Medium"):
        self.validate_task(title, deadline, priority)

        task = {
            "id": max(
                (item["id"] for item in self.tasks),
                default=0
            ) + 1,
            "title": title.strip(),
            "course": course.strip() or "General",
            "deadline": deadline.strip(),
            "priority": priority,
            "completed": False
        }

        self.tasks.append(task)
        return task

    def edit_task(self, task_id, title, course, deadline, priority):
        self.validate_task(title, deadline, priority)

        task = self.find_task(task_id)
        task.update({
            "title": title.strip(),
            "course": course.strip() or "General",
            "deadline": deadline.strip(),
            "priority": priority
        })

    def delete_task(self, task_id):
        task = self.find_task(task_id)
        self.tasks.remove(task)

    def toggle_completed(self, task_id):
        task = self.find_task(task_id)
        task["completed"] = not task["completed"]
        