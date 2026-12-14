"""LegacyCodexRefreshCollectionTests 的固定装配与业务帮助方法。"""
from contextlib import ExitStack
from unittest.mock import patch
from core.codex import token_refresh_service as refresh
from core.operations import task_gateway
from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_legacy_refresh as fixture


def _submit(tasks, accounts):
    from core.operations.task_center_legacy_codex_refresh import submit_legacy
    return submit_legacy(tasks, accounts)


class LegacyCodexRefreshCollectionFixture(PostgresTestCase):
    def setUp(self):
        store.reset_ready()
        store.init()
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(task_gateway, "notify_dispatch"))
        self.stack.enter_context(patch.object(refresh, "_register_worker"))
        self.stack.enter_context(patch.object(refresh, "_snapshot_for_submission",
            return_value={"CODEX_REQUEST_TIMEOUT": 17, "config_snapshot_revision": 31}))
        record_fixtures.seed_accounts([
            {"id": index, "email": f"legacy-refresh-{index}@example.test", "access_token": "isolated-at",
             "codex_status": "success", "codex_credential_state": "valid", "updated_at": "2000-01-01T00:00:00"}
            for index in range(1, 32)
        ])
        record_fixtures.seed_codex_credentials([
            {"filename": f"codex-legacy-refresh-{index}-free.json", "email": f"legacy-refresh-{index}@example.test",
             "content": {"email": f"legacy-refresh-{index}@example.test", "access_token": "isolated-access",
                         "refresh_token": "isolated-refresh", "expired": "2020-01-01T00:00:00Z"}}
            for index in range(1, 32)
        ])


    def tasks(self, ids):
        return {1000 + index: {"id": index, "task_type": "codex_token_refresh", "account_id": index,
            "status": "failed", "result_summary": {"filename": f"codex-legacy-refresh-{index}-free.json"},
            "data": {}} for index in ids}


    def accounts(self):
        return fixture.account_snapshots()
