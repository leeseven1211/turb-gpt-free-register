"""注册投影不得持另一来源 Job 阻塞运行时已经锁住的 Task。"""
from tests.storage_support.registration_source_lock_order import reverse_source_lock_race
from tests.support_pg import PostgresTestCase


class RegistrationSourceLockOrderTests(PostgresTestCase):
    def test_terminal_projection_does_not_invert_runtime_task_to_job_order(self):
        result = reverse_source_lock_race()
        self.assertEqual([], result['sqlstates'], '不得依赖数据库死锁检测或投影重试解除反序等待')
        self.assertEqual([], result['errors'])
        self.assertTrue(result['projection_reached_task'])
        self.assertEqual('stopped', result['status'])
        self.assertEqual(result['selected_job'], result['selected_source'])
