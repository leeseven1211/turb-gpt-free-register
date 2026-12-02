"""Sub2API 非活跃目标被动替代的隔离数据库回归。"""

from core.storage import postgres, records, sub2api as store
from core.storage import sub2api_monitor as monitor_store
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase


class Sub2ApiPassiveReplacementTests(PostgresTestCase):
    def setUp(self):
        self.backend = "passive-backend"
        self.email = "passive@example.test"
        self.filename = "codex-passive.json"
        self.content = {
            "email": self.email, "account_id": "fixture-openai",
            "access_token": "fixture-access", "refresh_token": "fixture-refresh",
        }
        self.account_id = records.insert_row(records.ACCOUNTS, {
            "email": self.email,
            "extra_json": {"sub2api_account_id": 318, "sub2api_backend_identity": self.backend, "note": 4},
        })
        self.credential_id = records.insert_row(records.CODEX_CREDENTIALS, {
            "email": self.email, "filename": self.filename, "content": self.content,
            "sub2_uploaded_count": 2, "sub2api_account_id": 318, "sub2api_backend_identity": self.backend,
        })
        self.generation = store.credential_generation(self.content)

    def _queue(self, target, *, backend=None, generation=None):
        return store.queue(
            self.filename, backend=backend or self.backend, email=self.email, account_id=self.account_id,
            credential_id=self.credential_id, generation=generation or self.generation,
            remote_account_ids=[target] if target else None, trigger="sub2api_monitor",
        )[0]

    def _set_job(self, job, **changes):
        assignments = ", ".join(f"{key}=%s" for key in changes)
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table()} SET {assignments} WHERE id=%s", (*changes.values(), job["id"]))

    def _repair(self, **changes):
        data = {"remote_account_ids": [318], "stage": "idle", "source_generation": self.generation, **changes}
        return store.save_repair(self.backend, self.account_id, **data)

    def _reconcile(self, *, confirmed=True, generation=None):
        from core.storage.sub2api_passive import reconcile_inactive_target

        return reconcile_inactive_target(
            self.credential_id, self.backend, 318, 320,
            generation=generation or self.generation, credentials_confirmed=confirmed,
        )

    def _jobs(self, backend=None):
        return {row["target_key"]: row for row in store.list_jobs(backend=backend or self.backend)}

    def test_success_migrates_exact_association_and_keeps_upload_metadata(self):
        generic = self._queue(None)
        old = self._queue(318)
        for job in (old, generic):
            self._set_job(job, status="success", remote_account_id=318)
        self._repair()

        self.assertTrue(self._reconcile())
        jobs = self._jobs()
        self.assertEqual({0: "superseded", 318: "superseded", 320: "success"}, {
            key: row["status"] for key, row in jobs.items()
        })
        self.assertEqual(318, jobs[0]["remote_account_id"])
        self.assertFalse(jobs[320]["dispatch_requested"])
        self.assertEqual([320], [row["remote_account_id"] for row in store.list_association_targets(self.backend)])

        row = records.get_row(records.CODEX_CREDENTIALS, self.credential_id)
        self.assertEqual((320, 2, self.content), (row["sub2api_account_id"], row["sub2_uploaded_count"], row["content"]))
        extra = records.get_row(records.ACCOUNTS, self.account_id)["extra_json"]
        self.assertEqual({"sub2api_account_id": 320, "sub2api_backend_identity": self.backend, "note": 4}, extra)
        state = store.get_repair(self.backend, self.account_id)
        self.assertEqual(("idle", [320], {"318": 320}), (state["stage"], state["remote_account_ids"], state["superseded_targets"]))
        self.assertFalse(self._reconcile())

    def test_cancelled_target_migrates_without_enabling_automatic_dispatch(self):
        old = self._queue(318)
        run = operation.create_runtime_task(task_type="sub2api_sync", account_id=self.account_id, email=self.email)["run"]
        run_id = run["id"]
        operation.request_run_cancel(run_id, reason="用户取消补传")
        before = operation.get_run(run_id)
        self._set_job(old, status="cancelled", run_id=run_id, error_code="sub2api_sync_cancelled")
        self._repair(stage="waiting_manual", last_code="sub2api_sync_cancelled", run_id=run_id)

        self.assertTrue(self._reconcile(confirmed=False))
        jobs = self._jobs()
        self.assertEqual(("superseded", run_id), (jobs[318]["status"], jobs[318]["run_id"]))
        self.assertEqual(("cancelled", False, None), (jobs[320]["status"], jobs[320]["dispatch_requested"], jobs[320]["run_id"]))
        self.assertEqual(before, operation.get_run(run_id))
        state = store.get_repair(self.backend, self.account_id)
        self.assertEqual(("waiting_manual", [320], "sub2api_sync_cancelled"), (state["stage"], state["remote_account_ids"], state["last_code"]))
        self.assertEqual({"queued": 0, "pending": 0}, store.enqueue_due(
            self.backend, lambda row, conn: self.fail("取消后不应创建补传 Run"),
        ))
        self.assertEqual([320], [row["remote_account_id"] for row in store.list_association_targets(self.backend)])

        new_content = {**self.content, "access_token": "new-generation"}
        records.patch_row(records.CODEX_CREDENTIALS, self.credential_id, {"content": new_content})
        updated_generation = store.credential_generation(new_content)
        self.assertEqual("cancelled", self._queue(320, generation=updated_generation)["status"])
        with records.transaction() as conn:
            monitor_store.queue_sync_many(conn, self.backend, [{
                "filename": self.filename, "account_id": self.account_id, "credential_id": self.credential_id,
                "email": self.email, "generation": updated_generation, "remote_account_ids": [320],
            }])
        self.assertEqual("cancelled", self._jobs()[320]["status"])

    def test_redacted_credentials_only_queue_targeted_sync(self):
        self._set_job(self._queue(318), status="linked")
        self._repair()

        self.assertTrue(self._reconcile(confirmed=False))
        job = self._jobs()[320]
        self.assertEqual(("pending", 320, True, None), (
            job["status"], job["remote_account_id"], job["dispatch_requested"], job["run_id"],
        ))
        state = store.get_repair(self.backend, self.account_id)
        self.assertEqual(("sync_wait", [320]), (state["stage"], state["remote_account_ids"]))
        self.assertEqual([320], [row["remote_account_id"] for row in store.list_association_targets(self.backend)])

    def test_cancelled_replacement_stops_pending_untargeted_sync_without_touching_other_targets(self):
        self._queue(None)
        self._set_job(self._queue(318), status="cancelled", error_code="sub2api_sync_cancelled")
        self._set_job(self._queue(319), status="linked")

        self.assertTrue(self._reconcile())
        jobs = self._jobs()
        self.assertEqual({0: "cancelled", 318: "superseded", 319: "linked", 320: "cancelled"}, {
            key: row["status"] for key, row in jobs.items()
        })
        self.assertIsNone(jobs[0]["remote_account_id"])
        self.assertFalse(jobs[0]["dispatch_requested"])
        self.assertEqual({"queued": 0, "pending": 0}, store.enqueue_due(
            self.backend, lambda row, conn: self.fail("停止后的泛补传不应创建 Run"),
        ))

    def test_concurrent_account_run_leaves_storage_untouched(self):
        self._set_job(self._queue(318), status="success")
        before = self._repair()
        operation.create_runtime_task(task_type="sub2api_manual_upload", account_id=self.account_id, email=self.email)

        self.assertFalse(self._reconcile())
        self.assertEqual([318], list(self._jobs()))
        self.assertEqual(before, store.get_repair(self.backend, self.account_id))
        self.assertEqual(318, records.get_row(records.CODEX_CREDENTIALS, self.credential_id)["sub2api_account_id"])

    def test_locked_old_job_defers_entire_migration(self):
        old = self._queue(318)
        self._set_job(old, status="success")
        before = self._repair()

        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT id FROM {store._table()} WHERE id=%s FOR UPDATE", (old["id"],))
            self.assertFalse(self._reconcile())

        self.assertEqual([318], list(self._jobs()))
        self.assertEqual(before, store.get_repair(self.backend, self.account_id))
        self.assertEqual(318, records.get_row(records.CODEX_CREDENTIALS, self.credential_id)["sub2api_account_id"])

    def test_other_targets_and_backend_keep_existing_jobs(self):
        self._set_job(self._queue(318), status="success")
        self._queue(319)
        self._queue(318, backend="other-backend")
        self._repair(remote_account_ids=[318, 319], stage="sync_wait")
        records.patch_row(records.ACCOUNTS, self.account_id, {
            "extra_json": {"sub2api_account_id": 318, "sub2api_backend_identity": "other-backend"},
        })
        records.patch_row(records.CODEX_CREDENTIALS, self.credential_id, {"sub2api_backend_identity": "other-backend"})

        self.assertTrue(self._reconcile())
        self.assertEqual("pending", self._jobs()[319]["status"])
        self.assertEqual("pending", self._jobs("other-backend")[318]["status"])
        self.assertEqual(318, records.get_row(records.CODEX_CREDENTIALS, self.credential_id)["sub2api_account_id"])
        self.assertEqual(318, records.get_row(records.ACCOUNTS, self.account_id)["extra_json"]["sub2api_account_id"])
        state = store.get_repair(self.backend, self.account_id)
        self.assertEqual(("sync_wait", [320, 319]), (state["stage"], state["remote_account_ids"]))

    def test_confirmed_token_keeps_existing_target_pending(self):
        self._set_job(self._queue(318), status="success")
        new = self._queue(320)
        self._set_job(new, dispatch_requested=False, stage="enable", error_code="fixture_failure")
        self._repair(remote_account_ids=[318, 320])

        self.assertTrue(self._reconcile())
        job = self._jobs()[320]
        self.assertEqual((new["id"], "pending", "enable", False, "fixture_failure"), (
            job["id"], job["status"], job["stage"], job["dispatch_requested"], job["error_code"],
        ))

    def test_other_backend_repair_keeps_ambiguous_legacy_extra_association(self):
        self._set_job(self._queue(318), status="success")
        store.save_repair("other-backend", self.account_id, remote_account_ids=[318], stage="idle")
        self._repair()
        records.patch_row(records.CODEX_CREDENTIALS, self.credential_id, {},
                          remove_data_keys=("sub2api_backend_identity",))
        extra = {"sub2api_account_id": 318, "note": 4}
        records.patch_row(records.ACCOUNTS, self.account_id, {"extra_json": extra})

        self.assertTrue(self._reconcile())
        self.assertEqual(318, records.get_row(records.CODEX_CREDENTIALS, self.credential_id)["sub2api_account_id"])
        self.assertEqual(extra, records.get_row(records.ACCOUNTS, self.account_id)["extra_json"])
        self.assertEqual([318], store.get_repair("other-backend", self.account_id)["remote_account_ids"])

    def test_confirmed_target_reuses_terminal_job_from_older_generation(self):
        self._set_job(self._queue(318), status="success")
        new = self._queue(320, generation="previous-generation")
        self._set_job(new, status="success", stage="complete", trigger="confirmation_counted")
        self._repair()

        self.assertTrue(self._reconcile())
        job = self._jobs()[320]
        self.assertEqual((new["id"], "success", self.generation, False), (
            job["id"], job["status"], job["generation"], job["dispatch_requested"],
        ))
        self.assertEqual(2, records.get_row(records.CODEX_CREDENTIALS, self.credential_id)["sub2_uploaded_count"])

    def test_stale_generation_keeps_old_association(self):
        self._set_job(self._queue(318), status="success")
        records.patch_row(records.CODEX_CREDENTIALS, self.credential_id, {
            "content": {**self.content, "access_token": "new-generation"},
        })

        self.assertFalse(self._reconcile())
        self.assertEqual([318], list(self._jobs()))
