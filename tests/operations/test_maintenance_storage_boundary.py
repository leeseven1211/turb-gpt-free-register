"""诊断与取消工作单元的业务边界约束。"""
import inspect
import unittest

from core.operations import diagnostic_maintenance, task_center_cancel


class MaintenanceStorageBoundaryTests(unittest.TestCase):
    def test_business_maintenance_does_not_manage_database_handles(self):
        for module in (diagnostic_maintenance, task_center_cancel):
            source = inspect.getsource(module)
            with self.subTest(module=module.__name__):
                for forbidden in ('._connect(', '.cursor(', '_cur(', 'common._', 'revisions._'):
                    self.assertNotIn(forbidden, source)

