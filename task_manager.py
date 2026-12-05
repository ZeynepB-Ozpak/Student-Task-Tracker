from datetime import datetime


class TaskManager:
    PRIORITIES = ("High", "Medium", "Low")
    TYPES = ("Assignment", "Exam")

    def __init__(self, tasks=None):
        self.tasks = []
        for raw_task in tasks or []:
            if not isinstance(raw_task, dict):
                raise ValueError("The task file contains an invalid record.")
            task = raw_task.copy()
            # Keep older QUADRA task files compatible with the new agenda fields.
            task.setdefault("type", "Assignment")
            task.setdefault("notes", "")
            task.setdefault("attachment", "")
            task.setdefault("reminders_sent", [])
            required = {"id", "title", "course", "deadline", "priority", "completed"}
            if not required.issubset(task):
                raise ValueError("A task record is missing required fields.")
            if type(task["id"]) is not int or task["id"] < 1:
                raise ValueError("Invalid task ID.")
            if any(existing["id"] == task["id"] for existing in self.tasks):
                raise ValueError("Duplicate task ID.")
            if not isinstance(task["course"], str) or type(task["completed"]) is not bool:
                raise ValueError("Invalid course or completion value.")
            self.validate_task(
                task["title"],
                task["deadline"],
                task["priority"],
                task["type"],
                task["course"],
            )
            if not isinstance(task["notes"], str) or not isinstance(task["attachment"], str):
                raise ValueError("Task notes and attachment path must be text.")
            if not isinstance(task["reminders_sent"], list):
                task["reminders_sent"] = []
            self.tasks.append(task)

    def validate_task(self, title, deadline, priority, task_type="Assignment", course="General"):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Task title cannot be empty.")
        if not isinstance(course, str) or not course.strip():
            raise ValueError("Course cannot be empty.")
        if not isinstance(deadline, str):
            raise ValueError("The deadline must be entered as text.")
        deadline = deadline.strip()
        try:
            parsed = datetime.strptime(deadline, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Enter a valid date in YYYY-MM-DD format.") from None
        if parsed.strftime("%Y-%m-%d") != deadline:
            raise ValueError("Date must use the YYYY-MM-DD format.")
        if priority not in self.PRIORITIES:
            raise ValueError("Priority must be High, Medium, or Low.")
        if task_type not in self.TYPES:
            raise ValueError("Choose Assignment or Exam.")

    def find_task(self, task_id):
        for task in self.tasks:
            if task["id"] == task_id:
                return task
        raise ValueError("Task not found.")

    def add_task(self, title, course, deadline, priority="Medium", task_type="Assignment"):
        self.validate_task(title, deadline, priority, task_type, course)
        task = {
            "id": max((item["id"] for item in self.tasks), default=0) + 1,
            "title": title.strip(),
            "course": course.strip(),
            "deadline": deadline.strip(),
            "priority": priority,
            "completed": False,
            "type": task_type,
            "notes": "",
            "attachment": "",
            "reminders_sent": [],
        }
        self.tasks.append(task)
        return task

    def edit_task(self, task_id, title, course, deadline, priority, task_type=None):
        task = self.find_task(task_id)
        task_type = task_type or task.get("type", "Assignment")
        self.validate_task(title, deadline, priority, task_type, course)
        if deadline.strip() != task["deadline"]:
            task["reminders_sent"] = []
        task.update(
            {
                "title": title.strip(),
                "course": course.strip(),
                "deadline": deadline.strip(),
                "priority": priority,
                "type": task_type,
            }
        )

    def delete_task(self, task_id):
        self.tasks.remove(self.find_task(task_id))

    def toggle_completed(self, task_id):
        task = self.find_task(task_id)
        task["completed"] = not task["completed"]