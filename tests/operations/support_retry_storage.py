"""TaskCenterRetryStorageTests 的固定装配与业务帮助方法。"""
from __future__ import annotations
from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_retry_history as history
from tests.storage_support import record_fixtures


class TaskCenterRetryStorageFixture(PostgresTestCase):
    def setUp(self):
        store.reset_ready()
        store.init()
        record_fixtures.seed_accounts([
            {"id": index, "email": f"center-retry-{index}@example.test", "access_token": "isolated-value",
             "status": "success", "updated_at": "2000-01-01T00:00:00"}
            for index in range(1, 104)
        ])


    def tasks(self, count=1, *, task_type="fixture_native", source_system="native_operations", account_offset=0):
        return history.failed_retry_tasks(count, task_type=task_type, source_system=source_system, account_offset=account_offset)
