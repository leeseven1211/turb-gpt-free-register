"""Sub2ApiConfirmationStoreTests：replacement_state 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from unittest.mock import Mock, patch
from core.storage import sub2api as store
from core.storage.operations import store as operation
from tests.storage_support import record_fixtures


class Sub2ApiConfirmationStoreReplacementStateCases:
    def test_confirm_sync_rejects_stale_generation_but_allows_orphan_success(self):
        self.assertFalse(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation="stale-generation",
                remote_account_id=1544,
            )
        )
        newer = {
            **record_fixtures.snapshot_codex_credential( self.credential_id)["content"],
            "account_id": "",
        }
        record_fixtures.update_codex_credential( self.credential_id, {"content": newer})
        self.assertTrue(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=store.credential_generation(newer),
                remote_account_id=1544,
            )
        )


    def test_replacement_requires_provider_identity_and_local_account(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._save_repair([1534])
        record_fixtures.update_codex_credential(

            self.credential_id,
            {"content": {**record_fixtures.snapshot_codex_credential( self.credential_id)["content"], "account_id": ""}},
        )
        self.assertFalse(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=store.credential_generation(
                    record_fixtures.snapshot_codex_credential( self.credential_id)["content"]
                ),
                remote_account_id=1544,
                replaced_job_id=old["id"],
                replaced_run_id=self.run_id,
            )
        )


    def test_replacement_uses_execution_fence_and_cannot_replace_cancelled_job(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="pending", stage="resolve_account", run_id=self.run_id)
        self._save_repair([1534])
        fence = {"execution_id": "execution-1", "lease_token": "lease-1"}
        with patch.object(operation, "fence_execution") as fence_execution:
            self.assertTrue(
                store.confirm_sync(
                    credential_id=self.credential_id,
                    backend=self.backend,
                    generation=self.generation,
                    remote_account_id=1544,
                    replaced_job_id=old["id"],
                    replaced_run_id=self.run_id,
                    fence=fence,
                )
            )
        fence_execution.assert_called_once()

        cancelled = self._queue(1551)
        self._set_job(cancelled["id"], status="cancelled", stage="cancelled", run_id=self.run_id)
        self.assertFalse(
            store.confirm_sync(
                credential_id=self.credential_id,
                backend=self.backend,
                generation=self.generation,
                remote_account_id=1552,
                replaced_job_id=cancelled["id"],
                replaced_run_id=self.run_id,
            )
        )


    def test_finish_does_not_let_superseded_worker_write_metadata_or_pending(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="superseded", stage="superseded", run_id=self.run_id)
        metadata = Mock()

        self.assertFalse(
            store.finish(
                old["id"],
                generation=self.generation,
                run_id=self.run_id,
                status="pending",
                stage="resolve_account",
                error_code="late-error",
                write_metadata=metadata,
            )
        )
        metadata.assert_not_called()
        self.assertEqual("superseded", store.list_jobs(backend=self.backend)[0]["status"])


    def test_queue_does_not_revive_superseded_target_without_manual_trigger(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="superseded", stage="superseded")

        rows = store.queue(
            self.filename,
            backend=self.backend,
            generation=self.generation,
            account_id=self.local_account_id,
            email=self.email,
            credential_id=self.credential_id,
            remote_account_ids=[1534],
            trigger="sub2api_monitor",
        )
        self.assertEqual("superseded", rows[0]["status"])
        self.assertEqual("superseded", store.list_jobs(backend=self.backend)[0]["status"])

        manual = store.queue(
            self.filename,
            backend=self.backend,
            generation=self.generation,
            account_id=self.local_account_id,
            email=self.email,
            credential_id=self.credential_id,
            remote_account_ids=[1534],
            trigger="manual",
        )
        self.assertEqual("pending", manual[0]["status"])


    def test_queue_does_not_revive_superseded_target_for_new_generation(self):
        old = self._queue(1534)
        self._set_job(old["id"], status="superseded", stage="superseded")
        newer = {**record_fixtures.snapshot_codex_credential( self.credential_id)["content"], "access_token": "new-access"}
        record_fixtures.update_codex_credential( self.credential_id, {"content": newer})
        new_generation = store.credential_generation(newer)

        rows = store.queue(
            self.filename,
            backend=self.backend,
            generation=new_generation,
            account_id=self.local_account_id,
            email=self.email,
            credential_id=self.credential_id,
            remote_account_ids=[1534],
            trigger="sub2api_monitor",
        )
        self.assertEqual("superseded", rows[0]["status"])
        self.assertEqual("superseded", store.list_jobs(backend=self.backend)[0]["status"])


    def test_save_repair_applies_confirmed_replacement_mapping_to_stale_snapshot(self):
        self._save_repair([1534, 1550])
        store.save_repair(
            self.backend,
            self.local_account_id,
            superseded_targets={"1534": 1544},
        )
        repair = store.save_repair(
            self.backend,
            self.local_account_id,
            stage="sync_wait",
            remote_account_ids=[1534, 1550],
        )
        self.assertEqual([1544, 1550], repair["remote_account_ids"])
        self.assertEqual({"1534": 1544}, repair["superseded_targets"])
        store.save_repair(self.backend, self.local_account_id, superseded_targets={"1544": 1560})
        repair = store.save_repair(
            self.backend, self.local_account_id, remote_account_ids=[1534, 1544, 1550],
        )
        self.assertEqual([1560, 1550], repair["remote_account_ids"])
