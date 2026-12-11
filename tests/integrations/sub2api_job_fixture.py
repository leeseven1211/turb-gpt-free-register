"""Sub2API 补传使用隔离 PostgreSQL，所有远端客户端均为模拟。"""

from __future__ import annotations

from unittest.mock import patch

from core.storage import codex, records
from core.storage.operations import store as operation
from core.storage.operations import legacy_task_store
from core.operations import task_gateway
from tests.support_settlement import install_native_settlement_fixture


class Sub2ApiJobFixture:
    def setUp(self):
        from core.integrations.sub2api import jobs
        from core.storage import sub2api as store

        self.jobs, self.store = jobs, store
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        operation.reset_ready()
        operation.init()
        store.init()
        self.account_id = records.insert_row(
            records.ACCOUNTS,
            {
                "email": "sync-job@example.test",
                "created_at": "2026-11-03T00:00:00Z",
                "updated_at": "2026-11-03T00:00:00Z",
                "access_token": "local-original",
            },
        )
        self.filename = "codex-sync-job@example.test-free.json"
        self.credential = {
            "email": "sync-job@example.test",
            "access_token": "fixture-at-1",
            "refresh_token": "fixture-rt-1",
            "id_token": "fixture-id-1",
        }
        codex.save_codex_credential_record(self.filename, self.credential)
        for mocked in (
            patch.object(jobs.client, "configured_backend_identity", return_value="backend-a", create=True),
            patch.object(task_gateway, "notify_dispatch"),
        ):
            mocked.start()
            self.addCleanup(mocked.stop)
        self.settlement_fixture = install_native_settlement_fixture(self, timeout=10)

    def tearDown(self):
        self.settlement_fixture.close()

    def execute(self, run_id):
        result = task_gateway._execute_operation_handler("sub2api_sync", run_id)
        self.settlement_fixture.wait_for_run_released(run_id)
        return result

    def rows(self):
        return self.store.list_jobs(filename=self.filename)

    def link_targets(self, *targets):
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        generation = self.store.credential_generation(credential["content"])
        with records.transaction() as conn:
            for target in targets:
                self.assertTrue(self.store.restore_manual_association(
                    conn, credential_id=credential["id"], backend="backend-a", generation=generation,
                    remote_account_id=target,
                ))
