from tests.storage_support import other_records
"""Sub2ApiAssociationTests：disconnection 场景，沿用原测试类收集与夹具。"""
import json
from unittest.mock import patch
from core.storage import sub2api as store
from core.storage import sub2api_schema
from tests.storage_support import record_fixtures
from tests.storage_support import sub2api_associations_scenario
from tests.storage_support import integration_lifecycle, sub2api_job_state
from tests.storage_support import sub2api_associations_disconnection_cases_transactions


class Sub2ApiAssociationsDisconnectionCases:
    def test_disconnect_clears_exact_associations_and_retains_history(self):
        old_generic = self._queue()[0]
        self._set_job(old_generic, values={"remote_account_id": 318})
        sub2api_associations_scenario.disconnect_clears_exact_associations_and_retains_history_database_3(self.account_id, self.backend, self.credential_id, self.email, self.filename, self.generation)
        self.assertTrue(self._confirm(319))
        self.assertTrue(self._confirm(318))
        self.assertTrue(self._confirm(318, backend="second-backend"))
        record_fixtures.update_codex_credential( self.credential_id, {
            "sub2api_account_id": 318, "sub2api_backend_identity": self.backend,
        })
        record_fixtures.update_account( self.account_id, {
            "extra_json": json.dumps({"sub2api_account_id": 318, "other": 4}),
        })
        store.save_repair(self.backend, self.account_id, remote_account_ids=[318, 319], stage="sync_wait")

        self.assertTrue(self._disconnect())
        self.assertEqual({"disconnected": True, "remote_account_ids": [319]}, self._policy())
        self.assertEqual({"disconnected": False, "remote_account_ids": [318]}, self._policy("second-backend"))
        old = [row for row in store.list_jobs(backend=self.backend) if row["remote_account_id"] == 318]
        self.assertEqual({0, 318}, {row["target_key"] for row in old})
        self.assertEqual({("disconnected", "remote_deleted", False)}, {
            (row["status"], row["stage"], row["dispatch_requested"]) for row in old
        })
        credential = other_records.snapshot_codex_credential(self.credential_id)
        self.assertIsNone(credential.get("sub2api_account_id"))
        self.assertEqual(3, credential["sub2_uploaded_count"])
        self.assertEqual(self.content, credential["content"])
        extra = other_records.snapshot_account(self.account_id)["extra_json"]
        self.assertEqual({"other": 4}, json.loads(extra) if isinstance(extra, str) else extra)
        self.assertEqual([319], store.get_repair(self.backend, self.account_id)["remote_account_ids"])
        store.save_repair(self.backend, self.account_id, remote_account_ids=[318, 319])
        self.assertEqual([319], store.get_repair(self.backend, self.account_id)["remote_account_ids"])


    def test_disconnection_fences_late_completion_and_new_generation(self):
        old = self._queue([318])[0]
        self._set_job(old, values={"run_id": 77, "status": "running"})
        self.assertTrue(self._disconnect())
        self.assertFalse(store.finish(
            old["id"], generation=self.generation, run_id=77, status="success", stage="complete",
            write_metadata=lambda: self.fail("迟到回执修改了凭证"),
        ))
        self.assertFalse(self._confirm(1000))
        updated_generation = store.credential_generation({**self.content, "access_token": "new"})
        self.assertEqual([], self._queue(generation=updated_generation))
        self._queue([318], generation=updated_generation)
        sub2api_associations_disconnection_cases_transactions.disconnection_fences_late_completion_and_new_generation_database_9(self.account_id, self.backend, self.credential_id, self.email, self.filename, updated_generation)
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
        self.assertEqual([(318, "disconnected")], [
            (row["remote_account_id"], row["status"]) for row in store.list_jobs(backend=self.backend)
        ])
        self.assertIsNone(other_records.snapshot_codex_credential(self.credential_id).get("sub2api_account_id"))


    def test_manual_retry_uses_the_specified_legacy_job_for_duplicate_target(self):
        legacy = self._queue()[0]
        self.assertTrue(self._confirm(318))
        self._set_job(legacy, values={"remote_account_id": 318})
        self.assertTrue(self._disconnect())
        retry = store.queue(
            self.filename, backend=self.backend, generation=self.generation,
            account_id=self.account_id, email=self.email, credential_id=self.credential_id,
            remote_account_ids=[318], preferred_job_id=legacy["id"],
        )[0]
        self.assertEqual((legacy["id"], "pending"), (retry["id"], retry["status"]))
        with self.assertRaises(ValueError):
            store.queue(
                self.filename, backend=self.backend, generation=self.generation,
                account_id=self.account_id, email=self.email, credential_id=self.credential_id + 100,
                remote_account_ids=[318], preferred_job_id=legacy["id"],
            )


    def test_explicit_retry_requeues_previously_successful_original_job(self):
        self.assertTrue(self._confirm(318))
        old = store.list_jobs(backend=self.backend)[0]
        self.assertEqual("success", self._queue([318])[0]["status"])
        retry = store.queue(
            self.filename, backend=self.backend, generation=self.generation,
            account_id=self.account_id, email=self.email, credential_id=self.credential_id,
            remote_account_ids=[318], preferred_job_id=old["id"],
        )[0]
        self.assertEqual((old["id"], "pending", "manual"), (retry["id"], retry["status"], retry["trigger"]))


    def test_manual_old_target_retries_without_releasing_automatic_guard(self):
        integration_lifecycle.operation_init()
        self._queue([318])
        self.assertTrue(self._disconnect())
        manual = self._queue([318], trigger="manual")[0]
        self.assertEqual("pending", manual["status"])
        self.assertEqual({"disconnected": True, "remote_account_ids": []}, self._policy())
        sub2api_job_state.fixed_admission(self.backend)
        self.assertIsNotNone(sub2api_job_state.begin_fixed_run(manual["id"], self.generation))
        store.finish(manual["id"], generation=self.generation, run_id=79, status="pending", stage="upload")
        self.assertEqual("disconnected", store.list_jobs(backend=self.backend)[0]["status"])
        self.assertEqual("pending", self._queue([318], trigger="manual")[0]["status"])


    def test_only_new_manual_target_restores_guard_without_double_counting(self):
        self.assertTrue(self._confirm(318))
        self.assertTrue(self._disconnect())
        self.assertFalse(sub2api_job_state.restore_manual_target(
            self.credential_id, self.backend, self.generation, 318,
        ))
        self.assertTrue(self._policy()["disconnected"])
        observed = sub2api_associations_disconnection_cases_transactions.only_new_manual_target_restores_guard_without_double_counting_database_5(self.backend, self.credential_id, self.generation)
        self.assertTrue(observed)
        self.assertEqual({"disconnected": False, "remote_account_ids": [320]}, self._policy())
        self.assertFalse(self._confirm(318))
        self._queue([318])
        self.assertEqual([(318, "disconnected"), (320, "linked")], [
            (row["remote_account_id"], row["status"]) for row in store.list_jobs(backend=self.backend)
        ])
        self.assertEqual(1, other_records.snapshot_codex_credential(self.credential_id)["sub2_uploaded_count"])
        self.assertEqual("pending", self._queue([320])[0]["status"])


    def test_manual_association_does_not_complete_existing_queued_sync(self):
        self._queue([318])
        self.assertTrue(self._disconnect())
        pending = self._queue([320])[0]
        self._set_job(pending, values={"status": "queued", "run_id": 71, "task_id": 72})
        observed = sub2api_associations_disconnection_cases_transactions.manual_association_does_not_complete_existing_queued_sync_database_5(self.backend, self.credential_id, self.generation)
        self.assertTrue(observed)
        self.assertFalse(self._policy()["disconnected"])
        actual = next(row for row in store.list_jobs(backend=self.backend) if row["id"] == pending["id"])
        self.assertEqual(("queued", 71, 72), (actual["status"], actual["run_id"], actual["task_id"]))


    def test_automatic_policy_keeps_other_target_from_current_credential_repair(self):
        self._queue([318])
        store.save_repair(self.backend, self.account_id, remote_account_ids=[318, 319], stage="sync_wait",
                          source_credential={"credential_id": self.credential_id, "email": self.email,
                                             "account_id": "fixture-openai", "user_id": "fixture-member", "targets": [318, 319]})
        self.assertTrue(self._disconnect())
        self.assertEqual({"disconnected": True, "remote_account_ids": [319]}, self._policy())


    def test_disconnect_preserves_ambiguous_account_association_from_another_backend(self):
        self._queue([318])
        self.assertTrue(self._confirm(318, backend="second-backend"))
        record_fixtures.update_account( self.account_id, {
            "extra_json": {"sub2api_account_id": 318, "other": 4},
        })
        self.assertTrue(self._disconnect())
        self.assertEqual(
            {"sub2api_account_id": 318, "other": 4}, other_records.snapshot_account(self.account_id)["extra_json"],
        )
        self.assertEqual({"disconnected": False, "remote_account_ids": [318]}, self._policy("second-backend"))


    def test_legacy_primary_and_extra_keep_other_credential_target(self):
        self._queue([318])
        other = record_fixtures.create_codex_credential( {
            "filename": "other-association.json", "email": self.email, "content": self.content,
        })
        store.queue(
            "other-association.json", backend="second-backend", generation=self.generation,
            account_id=None, email=self.email, credential_id=other, remote_account_ids=[318],
        )
        record_fixtures.update_codex_credential( self.credential_id, {"sub2api_account_id": 318})
        record_fixtures.update_account( self.account_id, {"extra_json": {"sub2api_account_id": 318}})
        self.assertTrue(self._disconnect())
        self.assertEqual(318, other_records.snapshot_codex_credential(self.credential_id)["sub2api_account_id"])
        self.assertEqual({"sub2api_account_id": 318}, other_records.snapshot_account(self.account_id)["extra_json"])


    def test_legacy_primary_and_extra_keep_other_backend_repair_only_target(self):
        self._queue([318])
        store.save_repair("second-backend", self.account_id, remote_account_ids=[318], stage="sync_wait")
        record_fixtures.update_codex_credential( self.credential_id, {"sub2api_account_id": 318})
        record_fixtures.update_account( self.account_id, {"extra_json": {"sub2api_account_id": 318}})
        self.assertTrue(self._disconnect())
        self.assertEqual(318, other_records.snapshot_codex_credential(self.credential_id)["sub2api_account_id"])
        self.assertEqual({"sub2api_account_id": 318}, other_records.snapshot_account(self.account_id)["extra_json"])


    def test_disconnect_binds_legacy_job_for_later_explicit_retry(self):
        old = self._queue([318])[0]
        self._set_job(old, values={"credential_id": None, "status": "cancelled"})
        self.assertTrue(self._disconnect())
        disconnected = store.list_jobs(backend=self.backend)[0]
        self.assertEqual(self.credential_id, disconnected["credential_id"])
        retry = store.queue(
            self.filename, backend=self.backend, generation=self.generation,
            account_id=self.account_id, email=self.email, credential_id=self.credential_id,
            remote_account_ids=[318], preferred_job_id=old["id"],
        )[0]
        self.assertEqual((old["id"], "pending"), (retry["id"], retry["status"]))
