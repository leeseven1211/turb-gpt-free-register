"""任务中心重跑的存储归属约束。"""
import inspect
import unittest


class RetryStorageBoundaryTests(unittest.TestCase):
    def test_retry_wave_keeps_connections_inside_storage(self):
        from core.operations import task_center_retry_wave, task_center_retry
        from core.operations import task_center_legacy_retry, task_center_legacy_codex_refresh, task_center_sentinel
        for module in (task_center_retry_wave, task_center_retry, task_center_legacy_retry,
                       task_center_legacy_codex_refresh, task_center_sentinel):
            with self.subTest(module=module.__name__):
                source = inspect.getsource(module)
                for forbidden in ('._connect(', '.transaction(', 'from psycopg', '_patch_many', 'records.'):
                    self.assertNotIn(forbidden, source)

