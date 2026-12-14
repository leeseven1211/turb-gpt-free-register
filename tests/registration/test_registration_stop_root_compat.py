"""停止投影普通读取兼容动态历史列，同时保留原整行返回范围。"""

from tests.storage_support.registration_stop_root_compat_facts import read_historical_attempts
from tests.support_pg import PostgresTestCase


class RegistrationStopRootCompatibilityTests(PostgresTestCase):
    def test_old_projection_without_additive_root_keeps_full_rows(self):
        actual = read_historical_attempts(additive_root=False)
        self.assertEqual({100, 200}, set(actual))
        self.assertEqual(1, actual[100]['id'])
        self.assertEqual('保留基础列外字段', actual[100]['retained_future_column'])
        self.assertNotIn('root_job_id', actual[100])
        self.assertEqual('保留历史身份', actual[200]['retained_future_column'])

    def test_additive_root_fallback_keeps_source_root_priority(self):
        actual = read_historical_attempts(additive_root=True)
        self.assertEqual({100, 200}, set(actual))
        self.assertEqual(999, actual[100]['root_job_id'])
        self.assertEqual(100, actual[100]['resolved_root'])
        self.assertEqual(2, actual[200]['id'])
        self.assertIsNone(actual[200]['source_root_job_id'])
        self.assertEqual(200, actual[200]['root_job_id'])
        self.assertEqual('保留回退身份', actual[200]['retained_future_column'])
