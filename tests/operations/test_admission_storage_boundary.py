"""任务中心重跑的存储归属约束。"""
import inspect
import unittest


class AdmissionStorageBoundaryTests(unittest.TestCase):
    def test_scheduler_readers_do_not_checkout_connections(self):
        from core.operations import concurrency_status, executor, operation_run_admission
        for module in (concurrency_status, executor, operation_run_admission):
            with self.subTest(module=module.__name__):
                source = inspect.getsource(module)
                self.assertNotIn('postgres.connect(', source)
                self.assertNotIn('read_managed_batch_limit(conn', source)
