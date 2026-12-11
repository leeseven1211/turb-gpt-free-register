"""Sub2API 补传使用隔离 PostgreSQL，所有远端客户端均为模拟。"""

from __future__ import annotations

from unittest.mock import patch

from core.storage import records
from core.storage.operations import store as operation
from core.operations import task_gateway
from tests.support_pg import PostgresTestCase
from tests.integrations.sub2api_job_fixture import Sub2ApiJobFixture


class Sub2ApiJobRetryTests(Sub2ApiJobFixture, PostgresTestCase):
    def test_task_center_retry_rebinds_original_job_to_new_execution(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        previous = self.rows()[0]
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError("upload", "sub2api_timeout", "模拟超时"),
        ):
            self.execute(previous["run_id"])
        task = operation.get_task(previous["task_id"])
        retry = task_gateway.operation_action("sub2api_sync", "retry", source_system="native_operations")
        receipt = retry(task)
        self.assertTrue(receipt["accepted"])
        current = self.rows()[0]
        self.assertEqual("queued", current["status"])
        self.assertNotEqual(previous["run_id"], current["run_id"])
        self.assertEqual(receipt["run_id"], current["run_id"])
        self.assertEqual(41, current["remote_account_id"])
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 41},
        ) as update:
            self.assertTrue(self.execute(current["run_id"])["ok"])
        update.assert_called_once()

    def test_task_center_retry_uses_original_credential_after_filename_reuse(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        previous = self.rows()[0]
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError("upload", "sub2api_timeout", "模拟超时"),
        ):
            self.execute(previous["run_id"])
        renamed = "codex-renamed-sync@example.test-free.json"
        records.patch_row(records.CODEX_CREDENTIALS, previous["credential_id"], {"filename": renamed})
        other_id = records.insert_row(records.CODEX_CREDENTIALS, {
            "filename": self.filename, "email": self.credential["email"],
            "content": {**self.credential, "access_token": "unrelated-access"},
        })
        receipt = self.jobs._retry(operation.get_task(previous["task_id"]))
        self.assertTrue(receipt["accepted"])
        current = next(row for row in self.store.list_jobs() if row["id"] == previous["id"])
        self.assertEqual(previous["credential_id"], current["credential_id"])
        self.assertNotEqual(other_id, current["credential_id"])
        self.assertEqual(renamed, current["filename"])
        self.assertEqual(receipt["run_id"], current["run_id"])
        self.assertEqual("queued", current["status"])

    def test_task_center_retry_preserves_selected_generic_job_with_duplicate_target(self):
        from core.storage import postgres

        self.jobs.queue_sync(self.filename)
        previous = self.rows()[0]
        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            side_effect=self.jobs.client.Sub2ApiSyncError("upload", "sub2api_timeout", "模拟超时"),
        ):
            self.execute(previous["run_id"])
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {postgres.qualified('sub2api_sync_jobs')} SET remote_account_id=41 WHERE id=%s",
                        (previous["id"],))
        self.store.queue(
            self.filename, backend="backend-a", generation=previous["generation"],
            account_id=self.account_id, credential_id=previous["credential_id"], email=self.credential["email"],
            remote_account_ids=[41], trigger="monitor",
        )
        # 直接建立同目标的 exact 历史行，覆盖旧泛上传与后来的定向上传同时存在的情况。
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"INSERT INTO {postgres.qualified('sub2api_sync_jobs')} "
                        "(filename,backend,target_key,remote_account_id,account_id,credential_id,email,generation,status) "
                        "VALUES (%s,'backend-a',41,41,%s,%s,%s,%s,'success') RETURNING id",
                        (self.filename, self.account_id, previous["credential_id"], self.credential["email"],
                         previous["generation"]))
            exact_id = cur.fetchone()[0]
        receipt = self.jobs._retry(operation.get_task(previous["task_id"]))
        self.assertTrue(receipt["accepted"])
        by_id = {row["id"]: row for row in self.rows()}
        self.assertEqual(receipt["run_id"], by_id[previous["id"]]["run_id"])
        self.assertNotEqual(previous["run_id"], by_id[previous["id"]]["run_id"])
        self.assertEqual("success", by_id[exact_id]["status"])

    def test_cancelled_worker_stays_cancelled_until_manual_retry(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        run_id = self.rows()[0]["run_id"]

        def cancel_before_request(auth, remote_id, **kwargs):
            operation.request_run_cancel(run_id, reason="用户取消补传")
            kwargs["checkpoint"]()

        with patch.object(
            self.jobs.client, "update_and_enable_configured_account", create=True, side_effect=cancel_before_request
        ):
            self.execute(run_id)
        self.jobs.enqueue_due()
        self.assertEqual("cancelled", self.rows()[0]["status"])
        self.assertEqual(run_id, self.rows()[0]["run_id"])
        self.jobs.queue_sync(self.filename, remote_account_ids=[41], trigger="manual")
        self.assertEqual("queued", self.rows()[0]["status"])
        self.assertNotEqual(run_id, self.rows()[0]["run_id"])

    def test_terminal_cancelled_run_is_not_recovered_as_pending(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        operation.finish_run(self.rows()[0]["run_id"], status="cancelled")
        self.jobs.enqueue_due()
        self.assertEqual("cancelled", self.rows()[0]["status"])
