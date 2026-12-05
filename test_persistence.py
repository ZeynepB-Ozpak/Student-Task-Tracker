import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
import storage
from task_manager import TaskManager


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for name, filename in [('TASKS_FILE', 'tasks.json'), ('SETTINGS_FILE', 'settings.json')]:
            p = patch.object(storage, name, Path(temp.name) / filename)
            p.start()
            self.addCleanup(p.stop)
        self.manager = TaskManager(storage.load_tasks())

    def add_task(self):
        return self.manager.add_task('Homework', 'Math', '2099-12-01', 'High')

    def reload_tasks(self):
        storage.save_tasks(self.manager.tasks)
        return TaskManager(storage.load_tasks())

    def test_DP01_task_survives_reload(self):
        task = self.add_task()
        self.assertEqual(self.reload_tasks().find_task(task['id']), task)

    def test_DP02_completion_survives_reload(self):
        task = self.add_task()
        self.manager.toggle_completed(task['id'])
        self.assertTrue(self.reload_tasks().find_task(task['id'])['completed'])

    def test_DP03_deleted_task_stays_deleted(self):
        task = self.add_task()
        storage.save_tasks(self.manager.tasks)
        self.manager.delete_task(task['id'])
        self.assertEqual(self.reload_tasks().tasks, [])

    def test_DP04_notes_and_attachment_path_survive(self):
        task = self.add_task()
        task.update(notes='Review chapter 2', attachment='attachments/example.pdf')
        saved = self.reload_tasks().find_task(task['id'])
        self.assertEqual(saved['notes'], 'Review chapter 2')
        self.assertEqual(saved['attachment'], 'attachments/example.pdf')

    def test_DP05_schedule_survives_reload(self):
        settings = storage.load_settings()
        settings['classes'].append(dict(day='Monday', course='Math', start='09:00', end='10:00', location='A101'))
        storage.save_settings(settings)
        self.assertEqual(storage.load_settings()['classes'], settings['classes'])

    def test_DP06_preferences_survive_reload(self):
        settings = storage.load_settings()
        settings.update(nickname='Test Student', dark_mode=True)
        storage.save_settings(settings)
        self.assertEqual(storage.load_settings(), settings)

    def test_DP07_reminder_history_survives_reload(self):
        task = self.add_task()
        task['reminders_sent'].append('reminder-7')
        self.assertEqual(self.reload_tasks().find_task(task['id'])['reminders_sent'], ['reminder-7'])

    def test_DP08_failed_write_preserves_previous_file(self):
        self.add_task()
        storage.save_tasks(self.manager.tasks)
        before = deepcopy(storage.load_tasks())
        self.manager.add_task('New task', 'Physics', '2099-12-02')
        with patch.object(storage.os, 'replace', side_effect=OSError('Test write failure')):
            with self.assertRaises(OSError):
                storage.save_tasks(self.manager.tasks)
        self.assertEqual(storage.load_tasks(), before)
        self.assertFalse(storage.TASKS_FILE.with_suffix('.json.tmp').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
