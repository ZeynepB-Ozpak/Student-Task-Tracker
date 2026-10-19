from datetime import datetime


class TaskManager:
    PRIORITIES = ("High", "Medium", "Low")

    def __init__(self, tasks=None):
        self.tasks = []

        for task in tasks if tasks is not None else []:
            if not isinstance(task, dict):
                raise ValueError("Dosyada geçersiz bir görev var.")

            required = {
                "id", "title", "course",
                "deadline", "priority", "completed"
            }

            if not required.issubset(task):
                raise ValueError("Dosyada eksik görev bilgileri var.")

            if type(task["id"]) is not int or task["id"] < 1:
                raise ValueError("Geçersiz görev ID değeri.")

            if any(t["id"] == task["id"] for t in self.tasks):
                raise ValueError("Tekrarlanan görev ID değeri.")

            if not isinstance(task["course"], str):
                raise ValueError("Ders adı metin olmalı.")

            if type(task["completed"]) is not bool:
                raise ValueError("Geçersiz tamamlanma durumu.")

            self.validate_task(
                task["title"], task["deadline"], task["priority"]
            )
            self.tasks.append(task.copy())

    def validate_task(self, title, deadline, priority):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Görev başlığı boş olamaz.")

        if not isinstance(deadline, str):
            raise ValueError("Tarih metin olarak girilmeli.")

        deadline = deadline.strip()

        try:
            parsed_date = datetime.strptime(deadline, "%Y-%m-%d")
        except ValueError:
            raise ValueError(
                "Geçerli tarih girin. Örnek: 2026-11-10"
            ) from None

        if parsed_date.strftime("%Y-%m-%d") != deadline:
            raise ValueError("Tarih YYYY-MM-DD biçiminde olmalı.")

        if priority not in self.PRIORITIES:
            raise ValueError("Öncelik High, Medium veya Low olmalı.")

    def find_task(self, task_id):
        for task in self.tasks:
            if task["id"] == task_id:
                return task

        raise ValueError("Görev bulunamadı.")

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
        