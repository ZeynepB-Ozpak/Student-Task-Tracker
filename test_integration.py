import unittest
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import date, timedelta
from copy import deepcopy
import main
import storage
from task_manager import TaskManager


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for name, filename in [('TASKS_FILE', 'tasks.json'), ('SETTINGS_FILE', 'settings.json')]:
            p = patch.object(storage, name, Path(temp.name) / filename)
            p.start()
            self.addCleanup(p.stop)
        self.app = main.QuadraAgenda.__new__(main.QuadraAgenda)
        self.app.manager = TaskManager(storage.load_tasks())
        self.app.settings = storage.load_settings()
        self.app.window = Mock()
        self.app.show_page = Mock()
        self.app.current_page = 'Dashboard'
        self.app.selected_task_ids = set()
        self.deadline = (date.today() + timedelta(days=10)).isoformat()

    def add_task(self):
        task = self.app.manager.add_task('Homework', 'Math', self.deadline, 'High')
        storage.save_tasks(self.app.manager.tasks)
        return task

    def submit_dialog(self, method, values, *args, fail_save=False):
        # Replace only the widgets; run the actual application save callback.
        variables = iter(values)
        callbacks = []
        def button(*a, **kw):
            callbacks.append(kw['command'])
            return Mock()
        with patch.object(main.tk, 'Toplevel'), patch.object(main.tk, 'Frame'), \
             patch.object(main.tk, 'Label'), patch.object(main.tk, 'StringVar', side_effect=lambda **kw: Mock(get=Mock(return_value=next(variables)))), \
             patch.object(main.ttk, 'Entry'), patch.object(main.ttk, 'Combobox'), \
             patch.object(main.ttk, 'Button', side_effect=button), patch.object(main, '_show_error') as error:
            method(*args)
            if fail_save:
                with patch.object(main, 'save_tasks', side_effect=OSError('Test write failure')):
                    callbacks[-1]()
            else:
                callbacks[-1]()
            return error.called

    def test_IT01_add_and_save(self):
        self.submit_dialog(self.app._task_dialog, ['Homework', 'Math', self.deadline, 'Assignment', 'High'])
        self.assertEqual(TaskManager(storage.load_tasks()).tasks[0]['title'], 'Homework')
        self.app.show_page.assert_called_with('Dashboard')

    def test_IT02_complete_and_refresh(self):
        task = self.add_task()
        self.app.selected_task_ids.add(task['id'])
        self.app._toggle_selected()
        self.assertTrue(storage.load_tasks()[0]['completed'])
        self.app.show_page.assert_called_with('Dashboard')
        # Verify the actual statistics rendering receives the completed count.
        self.app.content = Mock()
        with patch.object(main.tk, 'Frame'), patch.object(main.tk, 'Label') as label:
            self.app._build_stat_cards()
            texts = [c.kwargs['text'] for c in label.call_args_list]
            self.assertEqual(texts[texts.index('Completed') + 1], '1')

    def test_IT03_delete_and_save(self):
        task = self.add_task()
        self.app.selected_task_ids.add(task['id'])
        with patch.object(main, '_ask_yes_no', return_value=True):
            self.app._delete_selected()
        self.assertEqual(storage.load_tasks(), [])

    def test_IT04_edit_and_reload(self):
        task = self.add_task()
        self.submit_dialog(self.app._task_dialog, ['Updated', 'Physics', self.deadline, 'Exam', 'Low'], task)
        saved = TaskManager(storage.load_tasks()).find_task(task['id'])
        self.assertEqual((saved['title'], saved['course'], saved['type'], saved['priority']), ('Updated', 'Physics', 'Exam', 'Low'))

    def add_class(self, course='Math', start='09:00', end='10:00'):
        return self.submit_dialog(self.app._class_dialog, ['Monday', course, start, end, 'A101'])

    def test_IT05_save_and_reload_class(self):
        self.assertFalse(self.add_class())
        self.assertEqual(storage.load_settings()['classes'][0]['course'], 'Math')

    def test_IT06_reject_overlapping_classes(self):
        self.add_class()
        before = deepcopy(storage.load_settings()['classes'])
        self.add_class('Physics', '09:30', '10:30')
        self.assertEqual(storage.load_settings()['classes'], before, 'Overlapping class was saved')

    def test_IT07_add_and_remove_class(self):
        self.add_class()
        self.app.selected_class_index = 0
        with patch.object(main, '_ask_yes_no', return_value=True):
            self.app._delete_class()
        self.assertEqual(storage.load_settings()['classes'], [])

    def test_IT08_restore_after_failed_save(self):
        self.add_task()
        before = deepcopy(self.app.manager.tasks)
        error = self.submit_dialog(self.app._task_dialog, ['New task', 'Math', self.deadline, 'Assignment', 'High'], fail_save=True)
        self.assertTrue(error)
        self.assertEqual(storage.load_tasks(), before)
        self.assertEqual(self.app.manager.tasks, before, 'Unsaved task remains in memory')


if __name__ == '__main__':
    unittest.main(verbosity=2)
