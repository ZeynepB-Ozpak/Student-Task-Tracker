import unittest
import storage
import test_integration


class BoundaryTests(unittest.TestCase):
    setUp = test_integration.IntegrationTests.setUp
    submit_dialog = test_integration.IntegrationTests.submit_dialog
    add_class = test_integration.IntegrationTests.add_class

    def submit_task(self, title, deadline):
        return self.submit_dialog(self.app._task_dialog,
                                  [title, 'Math', deadline, 'Assignment', 'High'])

    def test_BT01_empty_title(self):
        self.assertTrue(self.submit_task('', self.deadline))
        self.assertEqual(storage.load_tasks(), [])

    def test_BT02_invalid_date(self):
        self.assertTrue(self.submit_task('Homework', '2028-02-30'))
        self.assertEqual(storage.load_tasks(), [])

    def test_BT03_leap_day(self):
        self.assertFalse(self.submit_task('Homework', '2028-02-29'))
        self.assertEqual(storage.load_tasks()[0]['deadline'], '2028-02-29')

    def test_BT04_midnight_start(self):
        self.assertFalse(self.add_class(start='00:00', end='01:00'))
        self.assertEqual(storage.load_settings()['classes'][0]['start'], '00:00')

    def test_BT05_invalid_end_time(self):
        self.assertTrue(self.add_class(start='23:00', end='24:00'))
        self.assertEqual(storage.load_settings()['classes'], [])

    def test_BT06_equal_start_end(self):
        self.assertTrue(self.add_class(start='09:00', end='09:00'))
        self.assertEqual(storage.load_settings()['classes'], [])

    def test_BT07_adjacent_classes(self):
        self.assertFalse(self.add_class(start='09:00', end='10:00'))
        self.assertFalse(self.add_class('Physics', '10:00', '11:00'))
        self.assertEqual(len(storage.load_settings()['classes']), 2)

    def test_BT08_end_before_start(self):
        self.assertTrue(self.add_class(start='10:00', end='09:00'))
        self.assertEqual(storage.load_settings()['classes'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
