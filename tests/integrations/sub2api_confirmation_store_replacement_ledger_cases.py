"""Sub2ApiConfirmationStoreTests：replacement_ledger 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from core.storage import sub2api as store
from tests.storage_support import record_fixtures
from tests.storage_support import sub2api_job_state, integration_failure_injection
from tests.storage_support import integration_private_facts


class Sub2ApiConfirmationStoreReplacementLedgerCases:
    def test_unconfirmed_replacement_wakes_same_generation_pending_target_job(self):
        existing = self._queue(1544)
        self._set_job(
            existing["id"],
            status="pending",
            stage="retry",
            trigger="monitor",
            dispatch_requested=False,
            error_code="sub2api_timeout",
            error="上次上传超时",
        )
        old = self._queue(1534)
        self._set_job(old["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._save_repair([1534, 1544])

        self.assertTrue(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=self.generation,
                remote_account_id=1544,
                replaced_job_id=old["id"],
                replaced_run_id=self.run_id,
                credentials_confirmed=False,
            )
        )

        jobs = {row["remote_account_id"]: row for row in store.list_jobs(backend=self.backend)}
        self.assertEqual(
            ("pending", "pending", "replacement", True, None, None),
            (
                jobs[1544]["status"],
                jobs[1544]["stage"],
                jobs[1544]["trigger"],
                jobs[1544]["dispatch_requested"],
                jobs[1544]["error_code"],
                jobs[1544]["error"],
            ),
        )


    def test_unconfirmed_replacement_rejects_cancelled_run_without_modifying_jobs_or_repair(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._save_repair([1534])
        integration_private_facts.operations_store_request_run_cancel(self.run_id, reason="用户取消补传")

        self.assertFalse(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=self.generation,
                remote_account_id=1544,
                replaced_job_id=old["id"],
                replaced_run_id=self.run_id,
                credentials_confirmed=False,
            )
        )

        jobs = store.list_jobs(backend=self.backend)
        self.assertEqual([(1534, "pending")], [
            (row["remote_account_id"], row["status"]) for row in jobs
        ])
        self.assertEqual([1534], store.get_repair(self.backend, self.local_account_id)["remote_account_ids"])


    def test_unconfirmed_replacement_keeps_other_targets_and_waits_for_real_upload(self):
        old = self._queue(1534)
        other = self._queue(1550)
        self._set_job(old["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._set_job(other["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._save_repair([1534, 1550])

        self.assertTrue(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=self.generation,
                remote_account_id=1544,
                replaced_job_id=old["id"],
                replaced_run_id=self.run_id,
                credentials_confirmed=False,
            )
        )

        jobs = {row["remote_account_id"]: row for row in store.list_jobs(backend=self.backend)}
        self.assertEqual("superseded", jobs[1534]["status"])
        self.assertEqual("pending", jobs[1550]["status"])
        self.assertEqual("pending", jobs[1544]["status"])
        repair = store.get_repair(self.backend, self.local_account_id)
        self.assertEqual(("sync_wait", [1544, 1550]), (repair["stage"], repair["remote_account_ids"]))


    def test_unconfirmed_replacement_rejects_stale_generation_without_creating_target(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._save_repair([1534])

        self.assertFalse(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation="stale-generation",
                remote_account_id=1544,
                replaced_job_id=old["id"],
                replaced_run_id=self.run_id,
                credentials_confirmed=False,
            )
        )

        self.assertEqual([(1534, "pending")], [
            (row["remote_account_id"], row["status"]) for row in store.list_jobs(backend=self.backend)
        ])
        self.assertEqual([1534], store.get_repair(self.backend, self.local_account_id)["remote_account_ids"])


    def test_busy_job_lock_rolls_back_confirmation_without_blocking(self):

        old = self._queue(1534)
        self._set_job(old["id"], status="running", run_id=self.run_id)
        self.assertFalse(sub2api_job_state.confirm_while_job_locked(old["id"], {
            "credential_id": self.credential_id, "backend": self.backend, "generation": self.generation,
            "remote_account_id": 1544, "replaced_job_id": old["id"], "replaced_run_id": self.run_id,
        }))
        self.assertEqual([(1534, "running")], [
            (row["remote_account_id"], row["status"]) for row in store.list_jobs(backend=self.backend)
        ])


    def test_busy_monitor_lock_does_not_overwrite_repair_snapshot(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="running", run_id=self.run_id)
        self._save_repair([1534])
        with store.repair_lock(self.backend, self.local_account_id) as acquired:
            self.assertTrue(acquired)
            self.assertFalse(store.confirm_sync(
                credential_id=self.credential_id, backend=self.backend, generation=self.generation,
                remote_account_id=1544, replaced_job_id=old["id"], replaced_run_id=self.run_id,
            ))
        self.assertEqual([1534], store.get_repair(self.backend, self.local_account_id)["remote_account_ids"])


    def test_confirm_replacement_keeps_other_targets_until_all_are_successful(self):
        old = self._queue(1534)
        other = self._queue(1550)
        self._set_job(old["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._set_job(other["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._save_repair([1534, 1550])
        record_fixtures.update_codex_credential(
             self.credential_id,
            {"sub2_sync_error": "sub2api_account_missing: 其他目标仍然不存在"},
        )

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
        repair = store.get_repair(self.backend, self.local_account_id)
        self.assertEqual(("sync_wait", [1544, 1550]), (repair["stage"], repair["remote_account_ids"]))
        credential = record_fixtures.snapshot_codex_credential( self.credential_id)
        self.assertEqual("sub2api_account_missing: 其他目标仍然不存在", credential["sub2_sync_error"])


    def test_orphan_credential_uses_content_email_for_success_receipt(self):
        content = {"email": "orphan@example.test", "access_token": "fixture-orphan"}
        credential_id = record_fixtures.create_codex_credential(

            {"filename": "codex-orphan@example.test-free.json", "content": content},
        )
        self.assertTrue(store.confirm_sync(
            credential_id=credential_id, backend=self.backend, generation=store.credential_generation(content),
            remote_account_id=1560, count_upload=True,
        ))
        job = store.list_jobs(filename="codex-orphan@example.test-free.json")[0]
        self.assertEqual("orphan@example.test", job["email"])
        self.assertIsNone(job["account_id"])


    def test_metadata_failure_rolls_back_success_job_and_counter_together(self):
        arguments = dict(
            credential_id=self.credential_id, backend=self.backend, generation=self.generation,
            remote_account_id=1544, count_upload=True,
        )
        with integration_failure_injection.fail_metadata_write():
            with self.assertRaises(RuntimeError):
                store.confirm_sync(**arguments)
        self.assertEqual([], store.list_jobs(backend=self.backend))
        self.assertTrue(store.confirm_sync(**arguments))
        credential = record_fixtures.snapshot_codex_credential( self.credential_id)
        self.assertEqual(1, credential["sub2_uploaded_count"])
