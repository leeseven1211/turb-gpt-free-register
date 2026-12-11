"""临时 schema 清空后，注册事实版本标记与进程缓存必须一起复位。"""

from core.storage import registration
from tests.support_pg import PostgresTestCase


class RegistrationFixtureIsolationTests(PostgresTestCase):
    def _assert_reinitialized(self):
        registration.init()
        result = registration.verify()
        self.assertTrue(result["ok"], result)
        self.assertNotIn("schema_version_missing", result.get("checks", {}))

    def test_01_first_test_initializes_version(self):
        self._assert_reinitialized()

    def test_02_next_test_reinitializes_after_truncate(self):
        self._assert_reinitialized()
