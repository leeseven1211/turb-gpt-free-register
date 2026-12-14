"""Sub2ApiConfirmationStoreTests：confirmation 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from unittest.mock import patch
from core.storage import sub2api as store
from core.storage import sub2api_schema
from tests.storage_support import record_fixtures
from tests.storage_support import integration_private_facts


class Sub2ApiConfirmationStoreConfirmationCases:
    def test_confirm_sync_records_one_success_for_same_target_idempotently(self):
        self.assertTrue(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=self.generation,
                remote_account_id=1544,
                count_upload=True,
            )
        )
        self.assertTrue(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=self.generation,
                remote_account_id=1544,
                count_upload=True,
            )
        )

        rows = store.list_jobs(backend=self.backend)
        self.assertEqual(1, len(rows))
        self.assertEqual(("success", "complete", 1544), (rows[0]["status"], rows[0]["stage"], rows[0]["remote_account_id"]))
        credential = record_fixtures.snapshot_codex_credential( self.credential_id)
        self.assertEqual(1, credential["sub2_uploaded_count"])
        self.assertEqual(1544, credential.get("sub2api_account_id"))
        self.assertEqual(self.backend, credential.get("sub2api_backend_identity"))


    def test_initialization_backfills_only_unambiguous_historical_success_without_counting_upload(self):
        old = self._queue(1544)
        self._set_job(old["id"], status="success", stage="complete")
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
            store.init()
        credential = record_fixtures.snapshot_codex_credential( self.credential_id)
        self.assertEqual(1544, credential.get("sub2api_account_id"))
        self.assertEqual(self.backend, credential.get("sub2api_backend_identity"))
        self.assertEqual(0, int(credential.get("sub2_uploaded_count") or 0))


    def test_initialization_does_not_guess_ambiguous_or_missing_historical_target(self):
        first = self._queue(1544)
        self._set_job(first["id"], status="success", stage="complete")
        second = self._queue(1555)
        self._set_job(second["id"], status="success", stage="complete")
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
        self.assertIsNone(record_fixtures.snapshot_codex_credential( self.credential_id).get("sub2api_account_id"))
        self._set_job(first["id"], status="superseded")
        self._set_job(second["id"], status="pending", error_code="sub2api_account_missing")
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
        self.assertIsNone(record_fixtures.snapshot_codex_credential( self.credential_id).get("sub2api_account_id"))


    def test_initialization_ignores_superseded_target_and_preserves_newer_receipt(self):
        first = self._queue(1534)
        self._set_job(first["id"], status="superseded")
        second = self._queue(1544)
        self._set_job(second["id"], status="success", stage="complete")
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
        self.assertEqual(1544, record_fixtures.snapshot_codex_credential( self.credential_id).get("sub2api_account_id"))
        record_fixtures.update_codex_credential( self.credential_id, {"sub2api_account_id": 1600})
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
        self.assertEqual(1600, record_fixtures.snapshot_codex_credential( self.credential_id).get("sub2api_account_id"))


    def test_initialization_does_not_backfill_other_backend_or_mismatched_identity(self):
        first = self._queue(1544)
        self._set_job(first["id"], status="success")
        second = store.queue(
            self.filename, backend="other-backend", generation=self.generation,
            account_id=self.local_account_id, email=self.email, credential_id=self.credential_id,
            remote_account_ids=[1544],
        )[0]
        self._set_job(second["id"], status="success")
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
        self.assertIsNone(record_fixtures.snapshot_codex_credential( self.credential_id).get("sub2api_account_id"))
        self._set_job(second["id"], status="superseded")
        self._set_job(first["id"], email="different@example.test")
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
        self.assertIsNone(record_fixtures.snapshot_codex_credential( self.credential_id).get("sub2api_account_id"))


    def test_confirm_replacement_supersedes_old_job_and_closes_repair(self):
        old = self._queue(1534)
        self._set_job(
            old["id"],
            status="pending",
            stage="resolve_account",
            error_code="sub2api_account_missing",
            error="目标账号已不存在",
            run_id=self.run_id,
        )
        self._save_repair([1534])

        self.assertTrue(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=self.generation,
                remote_account_id=1544,
                replaced_job_id=old["id"],
                replaced_run_id=self.run_id,
            )
        )

        jobs = {row["id"]: row for row in store.list_jobs(backend=self.backend)}
        self.assertEqual(("superseded", "superseded", 1534), (
            jobs[old["id"]]["status"],
            jobs[old["id"]]["stage"],
            jobs[old["id"]]["remote_account_id"],
        ))
        replacement = next(row for row in jobs.values() if row["remote_account_id"] == 1544)
        self.assertEqual(("success", "complete"), (replacement["status"], replacement["stage"]))
        repair = store.get_repair(self.backend, self.local_account_id)
        self.assertEqual(("idle", [1544]), (repair["stage"], repair["remote_account_ids"]))


    def test_confirmation_reuses_initial_upload_job_with_zero_target_key(self):
        initial = store.queue(
            self.filename, backend=self.backend, generation=self.generation,
            account_id=self.local_account_id, email=self.email,
            credential_id=self.credential_id,
        )[0]
        self._set_job(initial["id"], remote_account_id=1544, status="running", run_id=self.run_id)
        self.assertTrue(store.confirm_sync(
            credential_id=self.credential_id, backend=self.backend, generation=self.generation,
            remote_account_id=1544, count_upload=True,
        ))
        jobs = store.list_jobs(backend=self.backend)
        self.assertEqual(1, len(jobs))
        self.assertEqual(initial["id"], jobs[0]["id"])
        self.assertEqual("success", jobs[0]["status"])
        self.assertIsNone(jobs[0]["run_id"])


    def test_cancelled_run_prevents_replacement_even_before_job_cancellation(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="running", run_id=self.run_id)
        self._save_repair([1534])
        integration_private_facts.operations_store_request_run_cancel(self.run_id, reason="用户取消补传")
        self.assertFalse(store.confirm_sync(
            credential_id=self.credential_id, backend=self.backend, generation=self.generation,
            remote_account_id=1544, replaced_job_id=old["id"], replaced_run_id=self.run_id,
        ))
        jobs = store.list_jobs(backend=self.backend)
        self.assertEqual([(1534, "running")], [
            (row["remote_account_id"], row["status"]) for row in jobs
        ])
        self.assertEqual([1534], store.get_repair(self.backend, self.local_account_id)["remote_account_ids"])


    def test_readonly_confirmation_counts_first_real_upload_once(self):
        arguments = dict(
            credential_id=self.credential_id, backend=self.backend, generation=self.generation,
            remote_account_id=1544,
        )
        self.assertTrue(store.confirm_sync(**arguments))
        self.assertTrue(store.confirm_sync(**arguments, count_upload=True))
        self.assertTrue(store.confirm_sync(**arguments, count_upload=True))
        credential = record_fixtures.snapshot_codex_credential( self.credential_id)
        self.assertEqual(1, credential["sub2_uploaded_count"])


    def test_replacement_clears_only_resolved_missing_target_error_without_counting_upload(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="running", run_id=self.run_id)
        record_fixtures.update_codex_credential(
             self.credential_id,
            {"sub2_sync_error": "sub2api_account_missing: 目标账号已不存在"},
        )
        self.assertTrue(store.confirm_sync(
            credential_id=self.credential_id, backend=self.backend, generation=self.generation,
            remote_account_id=1544, replaced_job_id=old["id"], replaced_run_id=self.run_id,
        ))
        credential = record_fixtures.snapshot_codex_credential( self.credential_id)
        self.assertIsNone(credential.get("sub2_sync_error"))
        self.assertEqual(0, int(credential.get("sub2_uploaded_count") or 0))
