"""Sub2API 补传使用隔离 PostgreSQL，所有远端客户端均为模拟。"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from core.runtime.periodic import PeriodicThread
from tests.runtime.test_periodic_lifecycle import FakeThread
from unittest.mock import patch

from core.storage import codex, records
from core.storage.operations import store as operation
from core.storage.operations import legacy_task_store
from core.operations import task_gateway
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture


class Sub2ApiJobTests(PostgresTestCase):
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

    def test_busy_parent_leaves_pending_then_runs_without_openai(self):
        parent = task_gateway.submit_durable_operation(
            task_type="codex_token_refresh", account_id=self.account_id, email=self.credential["email"], dispatch=False
        )
        result = self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        self.assertTrue(result["pending"])
        self.assertIn(self.rows()[0]["status"], ("pending", "blocked_backend"))
        operation.finish_run(parent["run_id"], status="success")
        self.jobs.enqueue_due()
        queued = self.rows()[0]
        self.assertEqual("queued", queued["status"])
        with patch.object(
            self.jobs.client,
            "update_and_enable_configured_account",
            create=True,
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 41},
        ) as update:
            self.assertTrue(self.execute(queued["run_id"])["ok"])
        self.assertEqual(41, update.call_args.args[1])
        self.assertEqual("backend-a", update.call_args.kwargs["expected_backend"])
        self.assertEqual("success", self.rows()[0]["status"])
        self.assertEqual("local-original", codex.get_account_by_email(self.credential["email"])["access_token"])
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertEqual(41, credential.get("sub2api_account_id"))
        self.assertEqual("backend-a", credential.get("sub2api_backend_identity"))

    def test_each_remote_target_is_preserved_and_processed(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41, 42, 41])
        with patch.object(
            self.jobs.client,
            "update_and_enable_configured_account",
            create=True,
            side_effect=lambda auth, remote_id, **kw: {
                "uploaded": True,
                "enabled": True,
                "sub2api_account_id": remote_id,
            },
        ) as update:
            for _ in range(3):
                self.jobs.enqueue_due()
                for row in self.rows():
                    if row["status"] == "queued":
                        self.execute(row["run_id"])
        self.assertEqual({41, 42}, {call.args[1] for call in update.call_args_list})
        self.assertEqual(["success", "success"], [row["status"] for row in self.rows()])

    def test_failure_retries_fixed_target_with_bounded_backoff(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        with patch.object(
            self.jobs.client,
            "update_and_enable_configured_account",
            create=True,
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "reset_error", "sub2api_timeout", "模拟超时", uploaded=True, sub2api_account_id=41
            ),
        ):
            self.assertFalse(self.execute(self.rows()[0]["run_id"])["ok"])
        failed = self.rows()[0]
        self.assertEqual(
            ("pending", 41, 1, "sub2api_timeout"),
            (failed["status"], failed["remote_account_id"], failed["attempt_count"], failed["error_code"]),
        )
        self.assertGreater(failed["retry_in_seconds"], 0)
        self.assertLessEqual(failed["retry_in_seconds"], 300)
        self.assertEqual(0, self.jobs.enqueue_due()["queued"])
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        self.assertEqual("queued", self.rows()[0]["status"])

    def test_missing_target_reconciles_existing_healthy_replacement_without_upload(self):
        self.credential["account_id"] = "stable-provider-account"
        codex.save_codex_credential_record(self.filename, self.credential)
        self.store.save_repair(
            "backend-a", self.account_id, stage="sync_wait", remote_account_ids=[41],
            source_generation=self.jobs.credential_generation(self.credential),
        )
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        previous = self.rows()[0]
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在",
                sub2api_account_id=41,
            ),
        ), patch.object(self.jobs.client, "find_confirmed_replacement",
                        return_value=self.jobs.client.ReplacementCandidate(42, credentials_confirmed=True)):
            result = self.execute(previous["run_id"])
        self.assertTrue(result["ok"])
        by_target = {row["remote_account_id"]: row for row in self.rows()}
        self.assertEqual("superseded", by_target[41]["status"])
        self.assertEqual("success", by_target[42]["status"])
        repair = self.store.get_repair("backend-a", self.account_id)
        self.assertEqual([42], repair["remote_account_ids"])
        self.assertEqual("idle", repair["stage"])
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertEqual(0, int(credential.get("sub2_uploaded_count") or 0))

    def test_redacted_replacement_queues_sync_and_only_counts_confirmed_upload(self):
        from core.integrations.sub2api import monitor

        self.credential["account_id"] = "stable-provider-account"
        codex.save_codex_credential_record(self.filename, self.credential)
        codex.mark_codex_sub2_sync_error(self.filename, "sub2api_account_missing: 模拟旧目标不存在")
        self.store.save_repair(
            "backend-a", self.account_id, stage="sync_wait", remote_account_ids=[41],
            source_generation=self.jobs.credential_generation(self.credential),
        )
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        previous = self.rows()[0]
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在",
                sub2api_account_id=41,
            ),
        ), patch.object(
            self.jobs.client, "find_confirmed_replacement",
            return_value=self.jobs.client.ReplacementCandidate(42, credentials_confirmed=False),
        ):
            result = self.execute(previous["run_id"])
        self.assertTrue(result["ok"])
        by_target = {row["remote_account_id"]: row for row in self.rows()}
        self.assertEqual("superseded", by_target[41]["status"])
        self.assertEqual("pending", by_target[42]["status"])
        repair = self.store.get_repair("backend-a", self.account_id)
        self.assertEqual(([42], "sync_wait"), (repair["remote_account_ids"], repair["stage"]))
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertEqual(0, int(credential.get("sub2_uploaded_count") or 0))
        self.assertEqual("sub2api_account_missing: 模拟旧目标不存在", credential["sub2_sync_error"])
        self.jobs.enqueue_due()
        by_target = {row["remote_account_id"]: row for row in self.rows()}
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 42},
        ) as update:
            self.assertTrue(self.execute(by_target[42]["run_id"])["ok"])
        self.assertEqual(42, update.call_args.args[1])
        self.assertEqual("success", {row["remote_account_id"]: row for row in self.rows()}[42]["status"])
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertEqual(1, credential["sub2_uploaded_count"])
        self.assertIsNone(credential.get("sub2_sync_error"))
        monitor._queue_sync(
            "backend-a", self.account_id, repair, self.filename,
            self.jobs.credential_generation(self.credential), {"sync_queued": 0, "reasons": {}},
        )
        self.assertEqual("idle", self.store.get_repair("backend-a", self.account_id)["stage"])

    def test_confirmed_missing_target_without_replacement_disconnects(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在",
                sub2api_account_id=41,
            ),
        ), patch.object(self.jobs.client, "find_confirmed_replacement", return_value=None):
            result = self.execute(self.rows()[0]["run_id"])
        self.assertTrue(result["ok"])
        self.assertEqual("disconnected", self.rows()[0]["status"])
        self.assertEqual("sub2api_remote_deleted", self.rows()[0]["error_code"])
        self.assertEqual(0, self.jobs.enqueue_due()["queued"])

    def test_missing_target_replacement_writeback_conflict_does_not_disconnect(self):
        self.credential["account_id"] = "stable-provider-account"
        codex.save_codex_credential_record(self.filename, self.credential)
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在", sub2api_account_id=41,
            ),
        ), patch.object(
            self.jobs.client, "find_confirmed_replacement",
            return_value=self.jobs.client.ReplacementCandidate(42, credentials_confirmed=True),
        ), patch.object(self.store, "confirm_sync", return_value=False):
            result = self.execute(self.rows()[0]["run_id"])
        self.assertFalse(result["ok"])
        self.assertEqual("pending", self.rows()[0]["status"])
        self.assertEqual("sub2api_account_missing", self.rows()[0]["error_code"])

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

    def test_redacted_replacement_upload_failure_retries_new_target_without_reviving_old_one(self):
        self.credential["account_id"] = "stable-provider-account"
        codex.save_codex_credential_record(self.filename, self.credential)
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在",
                sub2api_account_id=41,
            ),
        ), patch.object(
            self.jobs.client, "find_confirmed_replacement",
            return_value=self.jobs.client.ReplacementCandidate(42, credentials_confirmed=False),
        ):
            self.assertTrue(self.execute(self.rows()[0]["run_id"])["ok"])
        self.jobs.enqueue_due()
        replacement = next(row for row in self.rows() if row["remote_account_id"] == 42)
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "upload", "sub2api_timeout", "模拟新目标上传超时", sub2api_account_id=42,
            ),
        ) as update:
            self.assertFalse(self.execute(replacement["run_id"])["ok"])
        self.assertEqual(42, update.call_args.args[1])
        by_target = {row["remote_account_id"]: row for row in self.rows()}
        self.assertEqual(("superseded", "pending"), (by_target[41]["status"], by_target[42]["status"]))
        self.assertEqual("sub2api_timeout", by_target[42]["error_code"])
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertEqual(0, int(credential.get("sub2_uploaded_count") or 0))
        self.assertIn("sub2api_timeout", credential["sub2_sync_error"])

    def test_cancellation_after_replacement_lookup_keeps_old_job_cancelled(self):
        self.credential["account_id"] = "stable-provider-account"
        codex.save_codex_credential_record(self.filename, self.credential)
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        run_id = self.rows()[0]["run_id"]

        def cancel_during_lookup(*args, **kwargs):
            operation.request_run_cancel(run_id, reason="用户取消补传")
            return self.jobs.client.ReplacementCandidate(42, credentials_confirmed=True)

        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在",
                sub2api_account_id=41,
            ),
        ), patch.object(self.jobs.client, "find_confirmed_replacement", side_effect=cancel_during_lookup):
            self.execute(run_id)
        self.assertEqual([(41, "cancelled")], [
            (row["remote_account_id"], row["status"]) for row in self.rows()
        ])

    def test_replacement_lookup_cannot_confirm_a_newer_credential_generation(self):
        self.credential["account_id"] = "stable-provider-account"
        codex.save_codex_credential_record(self.filename, self.credential)
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        original = self.rows()[0]
        newer = {**self.credential, "access_token": "newer-access"}

        def rotate_during_lookup(*args, **kwargs):
            codex.save_codex_credential_record(self.filename, newer)
            return self.jobs.client.ReplacementCandidate(42, credentials_confirmed=True)

        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在",
                sub2api_account_id=41,
            ),
        ), patch.object(self.jobs.client, "find_confirmed_replacement", side_effect=rotate_during_lookup):
            result = self.execute(original["run_id"])
        self.assertTrue(result["ok"])
        self.assertEqual([41], [row["remote_account_id"] for row in self.rows()])
        self.assertEqual(self.jobs.credential_generation(newer), self.rows()[0]["generation"])
        self.assertNotEqual("superseded", self.rows()[0]["status"])
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertIsNone(credential.get("sub2_sync_error"))

    def test_normal_oauth_success_records_current_target_and_upload_count(self):
        from core.codex import sub2api_sync

        self.credential["account_id"] = "stable-provider-account"
        codex.save_codex_credential_record(self.filename, self.credential)
        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 42,
                          "backend_identity": "backend-a"},
        ):
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": self.filename}, email=self.credential["email"],
                checkpoint=lambda: None, assert_lease=lambda: None,
            )
        self.assertEqual("success", result["status"])
        self.assertEqual([(42, "success")], [
            (row["remote_account_id"], row["status"]) for row in self.rows()
        ])
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertEqual(1, credential["sub2_uploaded_count"])

    def test_success_receipt_does_not_attach_to_recreated_same_filename(self):
        from core.codex import sub2api_sync

        original = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)

        def recreate_during_upload(*args, **kwargs):
            records.delete_rows(records.CODEX_CREDENTIALS, [original["id"]])
            codex.save_codex_credential_record(self.filename, self.credential)
            return {"uploaded": True, "enabled": True, "sub2api_account_id": 42,
                    "backend_identity": "backend-a"}

        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            side_effect=recreate_during_upload,
        ):
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": self.filename}, email=self.credential["email"],
                checkpoint=lambda: None, assert_lease=lambda: None,
            )
        self.assertTrue(result["uploaded"])
        self.assertEqual("sub2api_local_confirmation_conflict", result["error_code"])
        replacement = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertNotEqual(original["id"], replacement["id"])
        self.assertEqual(0, int(replacement.get("sub2_uploaded_count") or 0))
        self.assertIsNone(replacement.get("sub2_sync_error"))
        self.assertEqual([], self.rows())

    def test_success_receipt_follows_renamed_credential_by_original_id(self):
        from core.codex import sub2api_sync

        original = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        new_name = "codex-sync-job@example.test-plus.json"

        def rename_during_upload(*args, **kwargs):
            records.patch_row(records.CODEX_CREDENTIALS, original["id"], {"filename": new_name})
            return {"uploaded": True, "enabled": True, "sub2api_account_id": 42,
                    "backend_identity": "backend-a"}

        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            side_effect=rename_during_upload,
        ):
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": self.filename}, email=self.credential["email"],
                checkpoint=lambda: None, assert_lease=lambda: None,
            )
        self.assertEqual("success", result["status"])
        current = records.get_row(records.CODEX_CREDENTIALS, original["id"])
        self.assertEqual(1, current["sub2_uploaded_count"])
        self.assertEqual(new_name, self.store.list_jobs()[0]["filename"])

    def test_token_refresh_success_records_same_shared_confirmation(self):
        from core.codex import token_refresh_service

        codex.mark_codex_sub2_uploaded(self.filename)
        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 42,
                          "backend_identity": "backend-a"},
        ), patch.object(token_refresh_service._cfg, "CODEX_TOKEN_AUTO_SYNC_SUB2API", True):
            result = token_refresh_service._sync_sub2_if_needed(self.filename)
        self.assertEqual("success", result["status"])
        self.assertEqual([(42, "success")], [
            (row["remote_account_id"], row["status"]) for row in self.rows()
        ])
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        self.assertEqual(2, credential["sub2_uploaded_count"])

    def test_new_credential_generation_rejects_old_worker_result(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        previous = self.rows()[0]

        def replace(auth, remote_id, **kwargs):
            self.credential["access_token"] = "fixture-at-2"
            codex.save_codex_credential_record(self.filename, self.credential)
            self.jobs.queue_sync(self.filename, remote_account_ids=[41])
            return {"uploaded": True, "enabled": True, "sub2api_account_id": remote_id}

        with patch.object(self.jobs.client, "update_and_enable_configured_account", create=True, side_effect=replace):
            self.execute(previous["run_id"])
        current = self.rows()[0]
        self.assertNotEqual(previous["generation"], current["generation"])
        self.assertEqual("pending", current["status"])
        self.assertEqual(0, codex.list_codex_accounts()[0]["sub2_uploaded_count"])

    def test_backend_change_keeps_old_remote_id_off_new_backend(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41], delay_seconds=60)
        with patch.object(self.jobs.client, "configured_backend_identity", return_value="backend-b"):
            self.jobs.enqueue_due()
            new = self.jobs.queue_sync(self.filename)
        rows = self.rows()
        self.assertEqual(2, len(rows))
        self.assertEqual([41], [r["remote_account_id"] for r in rows if r["backend"] == "backend-a"])
        self.assertEqual([None], [r["remote_account_id"] for r in rows if r["backend"] == "backend-b"])
        self.assertTrue(new["accepted"])

    def test_failure_receipt_remembers_request_backend_and_remote_id(self):
        result = self.jobs.record_sync_failure(
            self.filename,
            {
                "backend_identity": "backend-old",
                "sub2api_account_id": 51,
                "stage": "enable_scheduling",
                "error_code": "sub2api_timeout",
                "error": "模拟超时",
            },
        )
        self.assertEqual("backend-old", result["items"][0]["backend"])
        self.assertEqual(51, result["items"][0]["remote_account_id"])
        self.assertEqual("pending", self.rows()[0]["status"])

    def test_restart_recovers_terminal_run_and_preserves_live_run(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        row = self.rows()[0]
        self.jobs.enqueue_due()
        self.assertEqual(row["run_id"], self.rows()[0]["run_id"])
        operation.finish_run(row["run_id"], status="failed")
        self.assertTrue(self.jobs._scheduler_ready())
        self.jobs.enqueue_due()
        recovered = self.rows()[0]
        self.assertEqual("queued", recovered["status"])
        self.assertNotEqual(row["run_id"], recovered["run_id"])

    def test_parallel_enqueue_has_one_active_run_and_no_credential_copy(self):
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda _: self.jobs.queue_sync(self.filename, remote_account_ids=[41]), range(3)))
        rows = self.rows()
        self.assertEqual(1, len(rows))
        stored = json.dumps(rows, default=str)
        run = operation.get_run(rows[0]["run_id"])
        for secret in self.credential.values():
            if secret.startswith("fixture-"):
                self.assertNotIn(secret, stored)
                self.assertNotIn(secret, json.dumps(run["data"]))

    def test_initial_upload_saves_resolved_id_for_next_retry(self):
        self.jobs.queue_sync(self.filename)
        with patch.object(
            self.jobs.client,
            "upload_and_enable_configured_codex_oauth_credential",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 61},
        ):
            self.assertTrue(self.execute(self.rows()[0]["run_id"])["ok"])
        self.credential["access_token"] = "fixture-at-2"
        codex.save_codex_credential_record(self.filename, self.credential)
        self.jobs.queue_sync(self.filename)
        with patch.object(
            self.jobs.client,
            "update_and_enable_configured_account",
            create=True,
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 61},
        ) as update:
            self.execute(self.rows()[0]["run_id"])
        self.assertEqual(61, update.call_args.args[1])

    def test_monitor_state_is_persistent_and_rejects_secret_fields(self):
        self.store.save_repair(
            "backend-a",
            self.account_id,
            stage="sync_wait",
            remote_account_ids=[41, 42],
            source_generation="digest",
            last_sync_generation="digest",
            next_attempt_at=None,
        )
        self.assertEqual([41, 42], self.store.get_repair("backend-a", self.account_id)["remote_account_ids"])
        self.assertEqual(1, len(self.store.list_repairs("backend-a")))
        with self.assertRaises(ValueError):
            self.store.save_repair("backend-a", self.account_id, access_token="must-not-persist")

    def test_failure_after_credential_changes_keeps_new_generation_pending(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        old = self.rows()[0]

        def replace_then_fail(*args, **kwargs):
            self.credential["access_token"] = "fixture-at-2"
            codex.save_codex_credential_record(self.filename, self.credential)
            raise self.jobs.client.Sub2ApiSyncError("upload", "sub2api_timeout", "模拟超时")

        with patch.object(
            self.jobs.client, "update_and_enable_configured_account", create=True, side_effect=replace_then_fail
        ):
            self.execute(old["run_id"])
        row = self.rows()[0]
        self.assertEqual(self.jobs.credential_generation(self.credential), row["generation"])
        self.assertIsNone(row["error_code"])
        self.assertFalse(codex.list_codex_accounts()[0].get("sub2_sync_error"))

    def test_expected_old_backend_blocks_new_backend_upload(self):
        result = self.jobs.queue_sync(self.filename, remote_account_ids=[41], expected_backend="backend-old")
        self.assertEqual("blocked_backend", result["items"][0]["status"])
        self.assertIsNone(result["run_id"])

    def test_completed_generation_is_idempotent_for_monitor(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        with patch.object(
            self.jobs.client,
            "update_and_enable_configured_account",
            create=True,
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 41},
        ):
            self.execute(self.rows()[0]["run_id"])
        before = self.rows()[0]
        result = self.jobs.queue_sync(self.filename, remote_account_ids=[41], trigger="monitor")
        self.assertFalse(result["pending"])
        self.assertEqual(before["run_id"], result["run_id"])
        self.assertEqual("success", self.rows()[0]["status"])

    def test_status_only_exposes_safe_aggregate(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        current = self.jobs.status()
        self.assertEqual({"queued": 1}, current["counts"])
        self.assertEqual(1, current["total"])
        self.assertNotIn("items", current)
        self.assertNotIn(self.credential["email"], json.dumps(current))

    def test_local_account_temporarily_missing_can_resume_same_generation(self):
        with patch.object(self.jobs.codex, "get_account_by_email", return_value=None):
            self.jobs.queue_sync(self.filename, remote_account_ids=[41], trigger="monitor")
        pending = self.rows()[0]
        self.assertEqual("sub2api_local_account_missing", pending["error_code"])
        self.jobs.queue_sync(self.filename, remote_account_ids=[41], trigger="monitor")
        self.assertEqual("queued", self.rows()[0]["status"])

    def test_monitor_switch_keeps_retry_producer_enabled(self):
        from config import sub2api as cfg

        with patch.object(cfg, "SUB2API_SYNC_RETRY_ENABLED", False), patch.object(cfg, "SUB2API_MONITOR_ENABLED", True):
            self.assertTrue(self.jobs._enabled())
        with (
            patch.object(cfg, "SUB2API_SYNC_RETRY_ENABLED", False),
            patch.object(cfg, "SUB2API_MONITOR_ENABLED", False),
        ):
            self.assertFalse(self.jobs._enabled())

    def test_repair_lock_is_exclusive_and_released(self):
        with self.store.repair_lock("backend-a", self.account_id) as acquired:
            self.assertTrue(acquired)
            with ThreadPoolExecutor(max_workers=1) as pool:

                def attempt():
                    with self.store.repair_lock("backend-a", self.account_id) as nested:
                        return nested

                self.assertFalse(pool.submit(attempt).result())
        with self.store.repair_lock("backend-a", self.account_id) as acquired:
            self.assertTrue(acquired)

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

    def test_explicit_pending_drains_with_global_switches_off_without_repeating_failure(self):
        from config import sub2api as cfg
        from core.storage import postgres

        parent = task_gateway.submit_durable_operation(
            task_type="codex_token_refresh", account_id=self.account_id, email=self.credential["email"], dispatch=False
        )
        with (
            patch.object(cfg, "SUB2API_SYNC_RETRY_ENABLED", False),
            patch.object(cfg, "SUB2API_MONITOR_ENABLED", False),
        ):
            self.jobs.queue_sync(self.filename, remote_account_ids=[41])
            self.assertTrue(self.jobs._scheduler_ready())
            operation.finish_run(parent["run_id"], status="success")
            self.jobs.enqueue_due()
            row = self.rows()[0]
            with patch.object(
                self.jobs.client,
                "update_and_enable_configured_account",
                create=True,
                side_effect=self.jobs.client.Sub2ApiSyncError("upload", "sub2api_timeout", "模拟超时"),
            ):
                self.execute(row["run_id"])
            self.assertFalse(self.jobs._scheduler_ready())
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {postgres.qualified('sub2api_sync_jobs')} SET next_attempt_at=now()")
            self.assertEqual(0, self.jobs.enqueue_due()["queued"])
            self.jobs.queue_sync(self.filename, remote_account_ids=[41], trigger="manual")
            self.assertEqual("queued", self.rows()[0]["status"])

    def test_archived_account_keeps_active_credential_dispatchable(self):
        records.patch_row(records.ACCOUNTS, self.account_id, {"archived": True})
        result = self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        self.assertEqual("queued", result["items"][0]["status"])
        with patch.object(self.jobs.client, "update_and_enable_configured_account",
                          return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 41}) as update:
            self.assertTrue(self.execute(result["run_id"])["ok"])
        self.assertEqual(41, update.call_args.args[1])
        self.assertEqual("success", self.rows()[0]["status"])

    def test_account_archived_after_dispatch_does_not_stop_worker(self):
        result = self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        records.patch_row(records.ACCOUNTS, self.account_id, {"archived": True})
        with patch.object(self.jobs.client, "update_and_enable_configured_account",
                          return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 41}) as update:
            self.assertTrue(self.execute(result["run_id"])["ok"])
        self.assertEqual(41, update.call_args.args[1])
        self.assertEqual("success", self.rows()[0]["status"])

    def test_archived_credential_is_blocked_before_dispatch(self):
        codex.archive_codex(self.filename, True)
        result = self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        self.assertEqual("blocked_archived", result["items"][0]["status"])
        self.assertEqual("sub2api_target_archived", result["items"][0]["error_code"])
        self.assertIsNone(result["run_id"])

    def test_archived_credential_is_rechecked_by_worker(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        codex.archive_codex(self.filename, True)
        with patch.object(self.jobs.client, "update_and_enable_configured_account", create=True) as update:
            self.execute(self.rows()[0]["run_id"])
        update.assert_not_called()
        self.assertEqual("blocked_archived", self.rows()[0]["status"])
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        self.assertEqual("blocked_archived", self.rows()[0]["status"])

    def test_renamed_credential_uses_stable_reference(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        row = self.rows()[0]
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        new_name = "codex-sync-job@example.test-plus.json"
        records.patch_row(records.CODEX_CREDENTIALS, credential["id"], {"filename": new_name})
        with patch.object(
            self.jobs.client,
            "update_and_enable_configured_account",
            create=True,
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 41},
        ) as update:
            self.assertTrue(self.execute(row["run_id"])["ok"])
        self.assertEqual(self.credential, update.call_args.args[0])
        current = self.store.list_jobs()[0]
        self.assertEqual((new_name, "success"), (current["filename"], current["status"]))

    def test_deleted_credential_is_blocked_without_infinite_recovery(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        row = self.rows()[0]
        credential = records.get_row_by(records.CODEX_CREDENTIALS, "filename", self.filename)
        records.delete_rows(records.CODEX_CREDENTIALS, [credential["id"]])
        with patch.object(self.jobs.client, "update_and_enable_configured_account", create=True) as update:
            self.execute(row["run_id"])
        update.assert_not_called()
        self.jobs.enqueue_due()
        self.assertEqual("blocked_missing_credential", self.rows()[0]["status"])
        self.assertEqual(row["run_id"], self.rows()[0]["run_id"])

    def test_invalid_configuration_does_not_interrupt_runtime_startup(self):
        with (
            patch.object(self.jobs, "_SCHEDULER", PeriodicThread("test-sub2api")),
            patch("core.runtime.process.get_runtime_context", return_value=None),
            patch.object(self.jobs, "_enabled", return_value=True),
            patch.object(
                self.jobs,
                "enqueue_due",
                side_effect=self.jobs.client.Sub2ApiSyncError(
                    "configuration", "sub2api_config_invalid", "模拟配置为空"
                ),
            ),
            patch.object(self.jobs.threading, "Thread", side_effect=FakeThread) as thread,
            self.assertLogs(self.jobs.logger, level="WARNING") as logged,
        ):
            self.assertTrue(self.jobs.start_periodic_sync())
            thread.assert_called_once()
            self.assertTrue(self.jobs.scheduler_status()["alive"])
            self.assertIn("sub2api_config_invalid", " ".join(logged.output))
            self.assertIn("sub2api_sync", task_gateway.registered_operation_types())
