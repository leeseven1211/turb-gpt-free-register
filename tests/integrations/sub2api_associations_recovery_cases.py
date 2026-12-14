from tests.storage_support import other_records
"""Sub2ApiAssociationTests：recovery 场景，沿用原测试类收集与夹具。"""
from core.storage import sub2api as store
from tests.storage_support import record_fixtures
from tests.storage_support import integration_private_facts
from tests.storage_support import sub2api_associations_recovery_cases_transactions


class Sub2ApiAssociationsRecoveryCases:
    def test_cancelled_replacement_blocks_generic_sync_but_keeps_other_targets(self):
        self.assertTrue(self._confirm(318))
        old = store.list_jobs(backend=self.backend)[0]
        self._set_job(old, values={"status": "cancelled", "trigger": "replacement"})
        store.save_repair(self.backend, self.account_id, remote_account_ids=[318, 319], stage="sync_wait",
                          source_credential={"credential_id": self.credential_id, "email": self.email,
                                             "account_id": "fixture-openai", "user_id": "fixture-member", "targets": [318, 319]})
        self.assertEqual({
            "disconnected": True, "reason_code": "sub2api_sync_cancelled", "remote_account_ids": [319],
        }, self._policy())
        self.assertFalse(self._confirm(318))
        self.assertFalse(self._confirm(999))
        self.assertEqual([319], [row["remote_account_id"] for row in self._queue()])


    def test_read_only_confirmation_defers_active_operation(self):
        self._queue([318])
        integration_private_facts.operations_store_create_runtime_task(
            task_type="sub2api_manual_upload", account_id=self.account_id, email=self.email,
        )
        self.assertFalse(self._disconnect())
        self.assertFalse(self._policy()["disconnected"])
        self.assertEqual("pending", store.list_jobs(backend=self.backend)[0]["status"])


    def test_manual_upload_can_record_link_for_archived_credential(self):
        record_fixtures.update_codex_credential( self.credential_id, {"archived": True})
        observed = sub2api_associations_recovery_cases_transactions.manual_upload_can_record_link_for_archived_credential_database_2(self.backend, self.credential_id, self.generation)
        self.assertTrue(observed)
        self.assertEqual("linked", store.list_jobs(backend=self.backend)[0]["status"])


    def test_candidates_include_cancelled_target_until_confirmed_deleted(self):
        old = self._queue([318])[0]
        self.assertTrue(self._confirm(318))
        self._set_job(old, values={"status": "cancelled"})
        unrelated = self._queue([319])[0]
        self._set_job(unrelated, values={"status": "superseded"})
        self.assertEqual([{
            "credential_id": self.credential_id, "account_id": self.account_id, "remote_account_id": 318,
        }], integration_private_facts.sub2api_list_association_targets(self.backend))
        candidates = integration_private_facts.sub2api_list_association_targets(self.backend, include_content=True)
        self.assertEqual([(self.credential_id, self.account_id, 318, self.generation)], [
            (row["credential_id"], row["account_id"], row["remote_account_id"], row["generation"])
            for row in candidates
        ])
        self.assertTrue(self._disconnect())
        self.assertEqual([], integration_private_facts.sub2api_list_association_targets(self.backend))
        self.assertTrue(other_records.snapshot_codex_credential(self.credential_id)["sub2_sync_error"]
                        .startswith("sub2api_remote_deleted:"))
