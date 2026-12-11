"""Sub2API 远端删除与手动恢复的隔离存储回归。"""

import json
from unittest.mock import patch

from psycopg.types.json import Jsonb

from core.storage import postgres, records, sub2api as store, sub2api_monitor as monitor_store
from core.storage import sub2api_schema
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase


class Sub2ApiAssociationTests(PostgresTestCase):
    def setUp(self):
        self.backend = "fixture-backend"
        self.email = "association@example.test"
        self.filename = "codex-association.json"
        self.account_id = records.insert_row(records.ACCOUNTS, {"email": self.email})
        self.content = {"email": self.email, "account_id": "fixture-openai", "user_id": "fixture-member",
                        "access_token": "fixture"}
        self.credential_id = records.insert_row(
            records.CODEX_CREDENTIALS,
            {"email": self.email, "filename": self.filename, "content": self.content},
        )
        self.generation = store.credential_generation(self.content)

    def _queue(self, targets=None, *, backend=None, trigger="sub2api_monitor", generation=None):
        rows = store.queue(
            self.filename, backend=backend or self.backend, email=self.email, account_id=self.account_id,
            credential_id=self.credential_id, generation=generation or self.generation,
            remote_account_ids=targets, trigger=trigger,
        )
        # 本组验证已有绑定的断联/恢复；未核验指定目标的拒绝由 workspace 回归覆盖。
        for row in rows:
            if row["remote_account_id"] and not row.get("credential_scope"):
                scope = {"email": self.email, "account_id": self.content["account_id"],
                         "user_id": self.content["user_id"]}
                self._set_job(row, values={"credential_scope": scope})
                row["credential_scope"] = scope
        return rows

    def _confirm(self, target, *, backend=None):
        return store.confirm_sync(
            credential_id=self.credential_id, backend=backend or self.backend,
            generation=self.generation, remote_account_id=target, count_upload=True,
        )

    def _disconnect(self, target=318, **kwargs):
        return store.disconnect_target(
            self.credential_id, self.backend, target, generation=self.generation, **kwargs,
        )

    def _policy(self, backend=None):
        return store.association_policy(self.credential_id, backend or self.backend)

    def _set_job(self, job, *, values):
        assignments = ", ".join(f"{key}=%s" for key in values)
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {store._table()} SET {assignments} WHERE id=%s",
                (*(Jsonb(value) if isinstance(value, dict) else value for value in values.values()), job["id"]),
            )

    def _row(self, table, key):
        return records.get_row(table, key)

    def test_disconnect_clears_exact_associations_and_retains_history(self):
        old_generic = self._queue()[0]
        self._set_job(old_generic, values={"remote_account_id": 318})
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"INSERT INTO {store._table()} "
                "(filename,backend,target_key,remote_account_id,account_id,credential_id,email,generation) "
                "VALUES (%s,%s,318,318,%s,%s,%s,%s)",
                (self.filename, self.backend, self.account_id, self.credential_id, self.email, self.generation),
            )
        self.assertTrue(self._confirm(319))
        self.assertTrue(self._confirm(318))
        self.assertTrue(self._confirm(318, backend="second-backend"))
        records.patch_row(records.CODEX_CREDENTIALS, self.credential_id, {
            "sub2api_account_id": 318, "sub2api_backend_identity": self.backend,
        })
        records.patch_row(records.ACCOUNTS, self.account_id, {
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
        credential = self._row(records.CODEX_CREDENTIALS, self.credential_id)
        self.assertIsNone(credential.get("sub2api_account_id"))
        self.assertEqual(3, credential["sub2_uploaded_count"])
        self.assertEqual(self.content, credential["content"])
        extra = self._row(records.ACCOUNTS, self.account_id)["extra_json"]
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
        with records.transaction() as conn:
            monitor_store.queue_sync_many(conn, self.backend, [{
                "filename": self.filename, "account_id": self.account_id, "credential_id": self.credential_id,
                "email": self.email, "generation": updated_generation, "remote_account_ids": [318],
            }])
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
        self.assertEqual([(318, "disconnected")], [
            (row["remote_account_id"], row["status"]) for row in store.list_jobs(backend=self.backend)
        ])
        self.assertIsNone(self._row(records.CODEX_CREDENTIALS, self.credential_id).get("sub2api_account_id"))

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
        operation.init()
        self._queue([318])
        self.assertTrue(self._disconnect())
        manual = self._queue([318], trigger="manual")[0]
        self.assertEqual("pending", manual["status"])
        self.assertEqual({"disconnected": True, "remote_account_ids": []}, self._policy())
        store.enqueue_due(self.backend, lambda row, conn: {"accepted": True, "task_id": 78, "run_id": 79})
        self.assertIsNotNone(store.begin(manual["id"], generation=self.generation, run_id=79))
        store.finish(manual["id"], generation=self.generation, run_id=79, status="pending", stage="upload")
        self.assertEqual("disconnected", store.list_jobs(backend=self.backend)[0]["status"])
        self.assertEqual("pending", self._queue([318], trigger="manual")[0]["status"])

    def test_only_new_manual_target_restores_guard_without_double_counting(self):
        self.assertTrue(self._confirm(318))
        self.assertTrue(self._disconnect())
        with records.transaction() as conn:
            self.assertFalse(store.restore_manual_association(
                conn, credential_id=self.credential_id, backend=self.backend,
                generation=self.generation, remote_account_id=318,
            ))
        self.assertTrue(self._policy()["disconnected"])
        with records.transaction() as conn:
            self.assertTrue(store.restore_manual_association(
                conn, credential_id=self.credential_id, backend=self.backend,
                generation=self.generation, remote_account_id=320,
            ))
        self.assertEqual({"disconnected": False, "remote_account_ids": [320]}, self._policy())
        self.assertFalse(self._confirm(318))
        self._queue([318])
        self.assertEqual([(318, "disconnected"), (320, "linked")], [
            (row["remote_account_id"], row["status"]) for row in store.list_jobs(backend=self.backend)
        ])
        self.assertEqual(1, self._row(records.CODEX_CREDENTIALS, self.credential_id)["sub2_uploaded_count"])
        self.assertEqual("pending", self._queue([320])[0]["status"])

    def test_manual_association_does_not_complete_existing_queued_sync(self):
        self._queue([318])
        self.assertTrue(self._disconnect())
        pending = self._queue([320])[0]
        self._set_job(pending, values={"status": "queued", "run_id": 71, "task_id": 72})
        with records.transaction() as conn:
            self.assertTrue(store.restore_manual_association(
                conn, credential_id=self.credential_id, backend=self.backend,
                generation=self.generation, remote_account_id=320,
            ))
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
        records.patch_row(records.ACCOUNTS, self.account_id, {
            "extra_json": {"sub2api_account_id": 318, "other": 4},
        })
        self.assertTrue(self._disconnect())
        self.assertEqual(
            {"sub2api_account_id": 318, "other": 4}, self._row(records.ACCOUNTS, self.account_id)["extra_json"],
        )
        self.assertEqual({"disconnected": False, "remote_account_ids": [318]}, self._policy("second-backend"))

    def test_legacy_primary_and_extra_keep_other_credential_target(self):
        self._queue([318])
        other = records.insert_row(records.CODEX_CREDENTIALS, {
            "filename": "other-association.json", "email": self.email, "content": self.content,
        })
        store.queue(
            "other-association.json", backend="second-backend", generation=self.generation,
            account_id=None, email=self.email, credential_id=other, remote_account_ids=[318],
        )
        records.patch_row(records.CODEX_CREDENTIALS, self.credential_id, {"sub2api_account_id": 318})
        records.patch_row(records.ACCOUNTS, self.account_id, {"extra_json": {"sub2api_account_id": 318}})
        self.assertTrue(self._disconnect())
        self.assertEqual(318, self._row(records.CODEX_CREDENTIALS, self.credential_id)["sub2api_account_id"])
        self.assertEqual({"sub2api_account_id": 318}, self._row(records.ACCOUNTS, self.account_id)["extra_json"])

    def test_legacy_primary_and_extra_keep_other_backend_repair_only_target(self):
        self._queue([318])
        store.save_repair("second-backend", self.account_id, remote_account_ids=[318], stage="sync_wait")
        records.patch_row(records.CODEX_CREDENTIALS, self.credential_id, {"sub2api_account_id": 318})
        records.patch_row(records.ACCOUNTS, self.account_id, {"extra_json": {"sub2api_account_id": 318}})
        self.assertTrue(self._disconnect())
        self.assertEqual(318, self._row(records.CODEX_CREDENTIALS, self.credential_id)["sub2api_account_id"])
        self.assertEqual({"sub2api_account_id": 318}, self._row(records.ACCOUNTS, self.account_id)["extra_json"])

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
        operation.create_runtime_task(
            task_type="sub2api_manual_upload", account_id=self.account_id, email=self.email,
        )
        self.assertFalse(self._disconnect())
        self.assertFalse(self._policy()["disconnected"])
        self.assertEqual("pending", store.list_jobs(backend=self.backend)[0]["status"])

    def test_manual_upload_can_record_link_for_archived_credential(self):
        records.patch_row(records.CODEX_CREDENTIALS, self.credential_id, {"archived": True})
        with records.transaction() as conn:
            self.assertTrue(store.restore_manual_association(
                conn, credential_id=self.credential_id, backend=self.backend,
                generation=self.generation, remote_account_id=320,
            ))
        self.assertEqual("linked", store.list_jobs(backend=self.backend)[0]["status"])

    def test_candidates_include_cancelled_target_until_confirmed_deleted(self):
        old = self._queue([318])[0]
        self.assertTrue(self._confirm(318))
        self._set_job(old, values={"status": "cancelled"})
        unrelated = self._queue([319])[0]
        self._set_job(unrelated, values={"status": "superseded"})
        self.assertEqual([{
            "credential_id": self.credential_id, "account_id": self.account_id, "remote_account_id": 318,
        }], store.list_association_targets(self.backend))
        candidates = store.list_association_targets(self.backend, include_content=True)
        self.assertEqual([(self.credential_id, self.account_id, 318, self.generation)], [
            (row["credential_id"], row["account_id"], row["remote_account_id"], row["generation"])
            for row in candidates
        ])
        self.assertTrue(self._disconnect())
        self.assertEqual([], store.list_association_targets(self.backend))
        self.assertTrue(self._row(records.CODEX_CREDENTIALS, self.credential_id)["sub2_sync_error"]
                        .startswith("sub2api_remote_deleted:"))
