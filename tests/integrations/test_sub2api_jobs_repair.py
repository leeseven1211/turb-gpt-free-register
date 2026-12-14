"""Sub2API 补传使用隔离 PostgreSQL，所有远端客户端均为模拟。"""

from __future__ import annotations

from unittest.mock import patch

from core.storage import codex
from tests.support_pg import PostgresTestCase
from tests.integrations.sub2api_job_fixture import Sub2ApiJobFixture
from tests.storage_support import integration_record_reads
from tests.storage_support import integration_private_facts


class Sub2ApiJobRepairTests(Sub2ApiJobFixture, PostgresTestCase):
    def test_missing_target_disconnects_without_replacement_lookup(self):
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
                        return_value=self.jobs.client.ReplacementCandidate(42, credentials_confirmed=True)) as lookup:
            result = self.execute(previous["run_id"])
        self.assertTrue(result["ok"])
        lookup.assert_not_called()
        self.assertEqual([(41, "disconnected")], [
            (row["remote_account_id"], row["status"]) for row in self.rows()
        ])
        repair = self.store.get_repair("backend-a", self.account_id)
        self.assertEqual([], repair["remote_account_ids"])
        self.assertEqual("disconnected", repair["stage"])
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(0, int(credential.get("sub2_uploaded_count") or 0))
        self.assertEqual(0, self.jobs.enqueue_due()["queued"])

    def test_missing_target_preserves_other_remote_target_and_upload_history(self):
        self.credential.update(account_id="stable-provider-account", user_id="stable-provider-member")
        codex.save_codex_credential_record(self.filename, self.credential)
        self.link_targets(41, 42)
        codex.mark_codex_sub2_uploaded(self.filename, sub2api_account_id=42, backend_identity="backend-a")
        self.store.save_repair(
            "backend-a", self.account_id, stage="sync_wait", remote_account_ids=[41, 42],
            source_generation=self.jobs.credential_generation(self.credential),
        )
        self.jobs.queue_sync(self.filename, remote_account_ids=[41, 42])
        previous = next(row for row in self.rows() if row["remote_account_id"] == 41)
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在",
                sub2api_account_id=41,
            ),
        ), patch.object(
            self.jobs.client, "find_confirmed_replacement",
            return_value=self.jobs.client.ReplacementCandidate(99, credentials_confirmed=False),
        ) as lookup:
            result = self.execute(previous["run_id"])
        self.assertTrue(result["ok"])
        lookup.assert_not_called()
        by_target = {row["remote_account_id"]: row for row in self.rows()}
        self.assertEqual({41, 42}, set(by_target))
        self.assertEqual("disconnected", by_target[41]["status"])
        self.assertIn(by_target[42]["status"], ("pending", "queued"))
        repair = self.store.get_repair("backend-a", self.account_id)
        self.assertEqual(([42], "sync_wait"), (repair["remote_account_ids"], repair["stage"]))
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(1, credential["sub2_uploaded_count"])
        self.assertEqual(42, credential["sub2api_account_id"])
        self.assertIsNone(credential.get("sub2_sync_error"))
        self.jobs.enqueue_due()
        by_target = {row["remote_account_id"]: row for row in self.rows()}
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 42},
        ) as update:
            self.assertTrue(self.execute(by_target[42]["run_id"])["ok"])
        self.assertEqual(42, update.call_args.args[1])
        self.assertEqual("success", {row["remote_account_id"]: row for row in self.rows()}[42]["status"])
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(2, credential["sub2_uploaded_count"])
        self.assertIsNone(credential.get("sub2_sync_error"))

    def test_missing_target_disconnects_without_waiting_for_remote_lookup(self):
        self.credential.update(account_id="stable-provider-account", user_id="stable-provider-user")
        codex.save_codex_credential_record(self.filename, self.credential)
        self.link_targets(41)
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在",
                sub2api_account_id=41,
            ),
        ), patch.object(self.jobs.client, "find_confirmed_replacement", side_effect=TimeoutError) as lookup:
            result = self.execute(self.rows()[0]["run_id"])
        self.assertTrue(result["ok"])
        lookup.assert_not_called()
        self.assertEqual("disconnected", self.rows()[0]["status"])
        self.assertEqual("sub2api_remote_deleted", self.rows()[0]["error_code"])
        self.assertEqual(0, self.jobs.enqueue_due()["queued"])

    def test_missing_target_disconnect_writeback_conflict_remains_pending(self):
        self.credential["account_id"] = "stable-provider-account"
        codex.save_codex_credential_record(self.filename, self.credential)
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在", sub2api_account_id=41,
            ),
        ), patch.object(self.store, "disconnect_target", return_value=False):
            result = self.execute(self.rows()[0]["run_id"])
        self.assertFalse(result["ok"])
        self.assertEqual("pending", self.rows()[0]["status"])
        self.assertEqual("sub2api_account_missing", self.rows()[0]["error_code"])

    def test_backend_change_after_missing_response_does_not_disconnect_original_target(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        backend = "backend-a"

        def change_backend_then_report_missing(*args, **kwargs):
            nonlocal backend
            backend = "backend-b"
            raise self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在", sub2api_account_id=41,
            )

        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=change_backend_then_report_missing,
        ), patch.object(
            self.jobs.client, "configured_backend_identity", side_effect=lambda: backend,
        ):
            self.assertFalse(self.execute(self.rows()[0]["run_id"])["ok"])
        row = self.rows()[0]
        self.assertEqual((41, "backend-a", "blocked_backend", "sub2api_backend_changed"),
                         (row["remote_account_id"], row["backend"], row["status"], row["error_code"]))
        self.assertFalse(self.store.association_policy(row["credential_id"], "backend-a")["disconnected"])

    def test_cancellation_after_missing_response_keeps_original_job_cancelled(self):
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        run_id = self.rows()[0]["run_id"]

        def cancel_then_report_missing(*args, **kwargs):
            integration_private_facts.operations_store_request_run_cancel(run_id, reason="用户取消补传")
            raise self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在", sub2api_account_id=41,
            )

        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=cancel_then_report_missing,
        ):
            self.execute(run_id)
        self.assertEqual([(41, "cancelled")], [
            (row["remote_account_id"], row["status"]) for row in self.rows()
        ])

    def test_missing_response_cannot_disconnect_a_newer_credential_generation(self):
        self.credential.update(account_id="stable-provider-account", user_id="stable-provider-member")
        codex.save_codex_credential_record(self.filename, self.credential)
        self.link_targets(41)
        self.jobs.queue_sync(self.filename, remote_account_ids=[41])
        original = self.rows()[0]
        newer = {**self.credential, "access_token": "newer-access"}

        def rotate_then_report_missing(*args, **kwargs):
            codex.save_codex_credential_record(self.filename, newer)
            raise self.jobs.client.Sub2ApiSyncError(
                "resolve_account", "sub2api_account_missing", "模拟旧目标不存在", sub2api_account_id=41,
            )

        with patch.object(
            self.jobs.client, "update_and_enable_configured_account",
            side_effect=rotate_then_report_missing,
        ):
            result = self.execute(original["run_id"])
        self.assertTrue(result["ok"])
        self.assertEqual([41], [row["remote_account_id"] for row in self.rows()])
        self.assertEqual(self.jobs.credential_generation(newer), self.rows()[0]["generation"])
        self.assertNotEqual("superseded", self.rows()[0]["status"])
        self.assertNotEqual("disconnected", self.rows()[0]["status"])
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertIsNone(credential.get("sub2_sync_error"))

    def test_automatic_generic_job_redirects_existing_associations_to_fixed_targets(self):
        self.jobs.queue_sync(self.filename, trigger="oauth_failure")
        original = self.rows()[0]
        codex.mark_codex_sub2_uploaded(self.filename, sub2api_account_id=41, backend_identity="backend-a")
        self.link_targets(41, 42)
        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 99},
        ) as upload:
            result = self.execute(original["run_id"])
        self.assertTrue(result["ok"])
        upload.assert_not_called()
        by_target = {row["target_key"]: row for row in self.rows()}
        self.assertEqual({0, 41, 42}, set(by_target))
        self.assertEqual("superseded", by_target[0]["status"])
        self.assertEqual([41, 42], [by_target[target]["remote_account_id"] for target in (41, 42)])
        self.assertTrue(all(by_target[target]["status"] in ("pending", "queued") for target in (41, 42)))
        credential = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(1, credential["sub2_uploaded_count"])
        self.credential["access_token"] = "fixture-at-new-generation"
        codex.save_codex_credential_record(self.filename, self.credential)
        self.jobs.queue_sync(self.filename, trigger="generation_changed")
        self.assertEqual("superseded", next(row for row in self.rows() if row["target_key"] == 0)["status"])

    def test_automatic_generic_job_rechecks_association_before_remote_import(self):
        self.jobs.queue_sync(self.filename, trigger="oauth_failure")
        original = self.rows()[0]
        imported = []

        def upload(_auth, *, checkpoint, **kwargs):
            self.link_targets(41)
            checkpoint()
            imported.append(99)
            return {"uploaded": True, "enabled": True, "sub2api_account_id": 99}

        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential", side_effect=upload,
        ):
            result = self.execute(original["run_id"])
        self.assertTrue(result["ok"])
        self.assertEqual([], imported)
        self.assertEqual([(0, "superseded"), (41, "pending")], [
            (row["target_key"], row["status"]) for row in self.rows()
        ])

    def test_automatic_generic_job_without_associations_still_allows_first_upload(self):
        self.jobs.queue_sync(self.filename, trigger="oauth_failure")
        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 61},
        ) as upload:
            self.assertTrue(self.execute(self.rows()[0]["run_id"])["ok"])
        upload.assert_called_once()
        self.assertEqual([(61, "success")], [
            (row["remote_account_id"], row["status"]) for row in self.rows()
        ])

    def test_manual_generic_job_retains_explicit_import_when_associated(self):
        self.jobs.queue_sync(self.filename, trigger="manual")
        codex.mark_codex_sub2_uploaded(self.filename, sub2api_account_id=41, backend_identity="backend-a")
        with patch.object(
            self.jobs.client, "upload_and_enable_configured_codex_oauth_credential",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 61},
        ) as upload:
            self.assertTrue(self.execute(self.rows()[0]["run_id"])["ok"])
        upload.assert_called_once()
        self.assertEqual([(61, "success")], [
            (row["remote_account_id"], row["status"]) for row in self.rows()
        ])
