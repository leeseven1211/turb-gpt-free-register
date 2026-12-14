"""Sub2API 补传使用隔离 PostgreSQL，所有远端客户端均为模拟。"""

from __future__ import annotations

from unittest.mock import patch

from core.storage import codex
from tests.support_pg import PostgresTestCase
from tests.integrations.sub2api_job_fixture import Sub2ApiJobFixture
from tests.storage_support import other_records
from tests.storage_support import integration_record_reads


class Sub2ApiJobCredentialTests(Sub2ApiJobFixture, PostgresTestCase):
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
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(1, credential["sub2_uploaded_count"])

    def test_oauth_existing_associations_queue_persisted_fixed_targets(self):
        from core.codex import sub2api_sync

        codex.mark_codex_sub2_uploaded(self.filename, sub2api_account_id=41, backend_identity="backend-a")
        self.link_targets(41, 42)
        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 99,
                          "backend_identity": "backend-a"},
        ) as upload:
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": self.filename}, email=self.credential["email"],
                checkpoint=lambda: None, assert_lease=lambda: None,
            )
        self.assertEqual("pending", result["status"])
        upload.assert_not_called()
        self.assertEqual([41, 42], [row["remote_account_id"] for row in self.rows()])
        self.assertEqual([41, 42], [row["target_key"] for row in self.rows()])
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(1, credential["sub2_uploaded_count"])

    def test_success_receipt_does_not_attach_to_recreated_same_filename(self):
        from core.codex import sub2api_sync

        original = integration_record_reads.find_codex_credential_by_filename( self.filename)

        def recreate_during_upload(*args, **kwargs):
            integration_record_reads.remove_codex_credentials( [original["id"]])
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
        replacement = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertNotEqual(original["id"], replacement["id"])
        self.assertEqual(0, int(replacement.get("sub2_uploaded_count") or 0))
        self.assertIsNone(replacement.get("sub2_sync_error"))
        self.assertEqual([], self.rows())

    def test_success_receipt_follows_renamed_credential_by_original_id(self):
        from core.codex import sub2api_sync

        original = integration_record_reads.find_codex_credential_by_filename( self.filename)
        new_name = "codex-sync-job@example.test-plus.json"

        def rename_during_upload(*args, **kwargs):
            other_records.update_codex_credential( original["id"], {"filename": new_name})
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
        current = other_records.snapshot_codex_credential( original["id"])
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
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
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

    def test_failure_after_credential_changes_keeps_new_generation_pending(self):
        self.credential.update(account_id="stable-provider-account", user_id="stable-provider-member")
        codex.save_codex_credential_record(self.filename, self.credential)
        self.link_targets(41)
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

    def test_archived_account_keeps_active_credential_dispatchable(self):
        other_records.update_account( self.account_id, {"archived": True})
        result = self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        self.assertEqual("queued", result["items"][0]["status"])
        with patch.object(self.jobs.client, "update_and_enable_configured_account",
                          return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 41}) as update:
            self.assertTrue(self.execute(result["run_id"])["ok"])
        self.assertEqual(41, update.call_args.args[1])
        self.assertEqual("success", self.rows()[0]["status"])

    def test_account_archived_after_dispatch_does_not_stop_worker(self):
        result = self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        other_records.update_account( self.account_id, {"archived": True})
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
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        new_name = "codex-sync-job@example.test-plus.json"
        other_records.update_codex_credential( credential["id"], {"filename": new_name})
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
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        integration_record_reads.remove_codex_credentials( [credential["id"]])
        with patch.object(self.jobs.client, "update_and_enable_configured_account", create=True) as update:
            self.execute(row["run_id"])
        update.assert_not_called()
        self.jobs.enqueue_due()
        self.assertEqual("blocked_missing_credential", self.rows()[0]["status"])
        self.assertEqual(row["run_id"], self.rows()[0]["run_id"])
