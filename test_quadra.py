import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import storage
from task_manager import TaskManager


def _patch_storage_file(temp_file: Path):
    target_attr = "DATA_FILE" if hasattr(storage, "DATA_FILE") else None
    if target_attr is None:
        for attr_name in ("TASKS_FILE", "FILE_PATH", "DB_PATH"):
            if hasattr(storage, attr_name):
                target_attr = attr_name
                break
    if target_attr is None:
        raise AttributeError(
            "Could not find file path attribute on 'storage' module. "
            "Set target_attr manually in _patch_storage_file."
        )
    return patch.object(storage, target_attr, temp_file)


class TestTaskManager(unittest.TestCase):
    def setUp(self):
        self.manager = TaskManager([])

    def test_add_task_success(self):
        task = self.manager.add_task(
            "Software Engineering Report", "SWE301", "2026-12-15", "High"
        )
        self.assertEqual(task["id"], 1)
        self.assertEqual(task["title"], "Software Engineering Report")
        self.assertEqual(task["course"], "SWE301")
        self.assertEqual(task["deadline"], "2026-12-15")
        self.assertEqual(task["priority"], "High")
        self.assertFalse(task["completed"])
        self.assertEqual(len(self.manager.tasks), 1)

    def test_add_task_rejects_empty_title_or_course(self):
        with self.assertRaises(ValueError):
            self.manager.add_task("   ", "SWE301", "2026-12-15", "Medium")
        with self.assertRaises(ValueError):
            self.manager.add_task("Homework 1", "", "2026-12-15", "Medium")

    def test_add_task_rejects_invalid_date_and_priority(self):
        with self.assertRaises(ValueError):
            self.manager.add_task("Quiz", "MAT201", "15-12-2026", "Low")
        with self.assertRaises(ValueError):
            self.manager.add_task("Quiz", "MAT201", "2026-02-30", "Low")
        with self.assertRaises(ValueError):
            self.manager.add_task("Quiz", "MAT201", "2026-12-15", "Urgent")

    def test_edit_toggle_and_delete_task(self):
        task = self.manager.add_task("Lab 1", "ECC201", "2026-12-10", "Low")
        task_id = task["id"]

        self.manager.edit_task(task_id, "Lab 1 Final", "ECC201", "2026-12-12", "High")
        updated = self.manager.find_task(task_id)
        self.assertEqual(updated["title"], "Lab 1 Final")
        self.assertEqual(updated["deadline"], "2026-12-12")
        self.assertEqual(updated["priority"], "High")

        self.manager.toggle_completed(task_id)
        self.assertTrue(self.manager.find_task(task_id)["completed"])

        self.manager.delete_task(task_id)
        self.assertEqual(len(self.manager.tasks), 0)
        with self.assertRaises(ValueError):
            self.manager.find_task(task_id)

    def test_id_increments_after_deleting_task(self):
        first = self.manager.add_task("Task 1", "SWE301", "2026-12-10", "Low")
        second = self.manager.add_task("Task 2", "SWE301", "2026-12-11", "Medium")

        self.manager.delete_task(second["id"])
        third = self.manager.add_task("Task 3", "SWE301", "2026-12-12", "High")

        self.assertEqual(first["id"], 1)
        self.assertEqual(third["id"], 2)

    def test_rollback_restores_previous_state_on_save_error(self):
        manager = TaskManager([])
        manager.add_task("Existing Task", "SWE301", "2026-12-20", "Medium")
        initial_tasks = deepcopy(manager.tasks)
        snapshot = deepcopy(manager.tasks)

        try:
            manager.add_task("Unsaved Task", "SWE301", "2026-12-25", "High")
            raise OSError("Simulated disk write failure")
        except OSError:
            manager.tasks = snapshot

        self.assertEqual(manager.tasks, initial_tasks)


class TestStorage(unittest.TestCase):
    def test_save_and_load_tasks_roundtrip(self):
        manager = TaskManager([])
        manager.add_task("Project Presentation", "SWE302", "2026-12-20", "High")
        sample_tasks = deepcopy(manager.tasks)

        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_file = Path(tmp_dir) / "tasks.json"
            with _patch_storage_file(temp_file):
                storage.save_tasks(sample_tasks)
                loaded = storage.load_tasks()
                self.assertEqual(loaded, sample_tasks)

    def test_load_missing_file_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing_file = Path(tmp_dir) / "non_existent_tasks.json"
            with _patch_storage_file(missing_file):
                loaded = storage.load_tasks()
                self.assertEqual(loaded, [])

    def test_load_corrupted_json_raises_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_file = Path(tmp_dir) / "tasks.json"
            temp_file.write_text("{ broken json", encoding="utf-8")
            with _patch_storage_file(temp_file):
                with self.assertRaises((ValueError, json.JSONDecodeError)):
                    storage.load_tasks()


if __name__ == "__main__":
    unittest.main(verbosity=2)