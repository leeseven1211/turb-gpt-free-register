"""验证注册事实版本和 Operation Run 首次诊断的真实关联。"""
from unittest.mock import patch

from core import account_task_store
from core.operations.diagnostics.adapters.registration import registration_diagnostic_source, registration_observation
from core.storage import records, registration
from core.storage.operations import common, projection, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures


class RegistrationDiagnosticProjectionTests(PostgresTestCase):
    def setUp(self):
        import os

        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(common._schema_name(), self.schema)
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        store.reset_ready()
        store.init()
        registration.reset_ready()
        registration.init()

    def make_terminal(self, name, *, root_job_id=None, status="failed", batch_id=None):
        job_id = record_fixtures.create_registration_job({
            "job_uuid": f"compat-{name}", "status": status, "job_type": "registration_resume",
            **({"batch_id": batch_id} if batch_id else {}),
            "created_at": "2026-10-08T12:00:00Z", "updated_at": "2026-10-08T12:02:00Z",
            "completed_at": "2026-10-08T12:02:00Z", "error_message": "合成原错误正文",
            **({"root_job_id": root_job_id, "parent_job_id": root_job_id} if root_job_id else {}),
        })
        store.sync_registration_job(job_id)
        job = record_fixtures.snapshot_registration_job(job_id)
        source_run = registration.start_run(
            job["attempt_id"], job_id=job_id, action_type="registration_resume",
            execution_id=f"driver-{name}", initial_status="running",
        )
        facts = {"cause_code": "protocol_post_otp_transport_failed",
                 "registration_diagnostics": {"operation": "otp_validate", "http_status": 403}}
        diagnostic = registration_observation(facts, status=status, driver="protocol_oss_2")
        marker = registration_diagnostic_source(diagnostic, "protocol_oss_2")
        finished = registration.finish_run(source_run["id"], status=status, result_summary={
            **facts, "registration_diagnostic_source": marker,
        })
        source = {key: source_run[key] for key in ("id", "job_id", "attempt_id", "execution_id")}
        source.update(status=status, source=marker, result_summary=finished["result_summary"])
        return job_id, source, diagnostic

    def test_current_and_historical_run_own_diagnostics_across_ordinary_sync(self):
        old_job, old_source, old_diagnostic = self.make_terminal("older")
        new_job, new_source, new_diagnostic = self.make_terminal("newer", root_job_id=old_job)
        original_error = record_fixtures.snapshot_registration_job(old_job)["error_message"]
        with patch.object(projection, "_upsert_registration_job", side_effect=AssertionError("不允许全量投影")):
            self.assertEqual("source_changed", store.refresh_registration_diagnostic(
                old_job, diagnostic=old_diagnostic,
                expected_registration_run={**old_source, "id": new_source["id"]},
            )["reason"])
            self.assertEqual("source_changed", store.refresh_registration_diagnostic(
                old_job, diagnostic=old_diagnostic,
                expected_registration_run={**old_source, "attempt_id": 99999},
            )["reason"])
            self.assertEqual("source_changed", store.refresh_registration_diagnostic(
                old_job, diagnostic=old_diagnostic,
                expected_registration_run={**old_source, "execution_id": new_source["execution_id"]},
            )["reason"])
            with common._connect() as conn:
                conn.execute(f"UPDATE {common._table('registration_runs')} "
                             "SET result_summary=jsonb_set(result_summary,'{registration_diagnostics,http_status}','401') "
                             "WHERE id=%s", (old_source["id"],))
            self.assertEqual("source_changed", store.refresh_registration_diagnostic(
                old_job, diagnostic=old_diagnostic, expected_registration_run=old_source,
            )["reason"])
            with common._connect() as conn:
                conn.execute(f"UPDATE {common._table('registration_runs')} "
                             "SET result_summary=jsonb_set(result_summary,'{registration_diagnostics,http_status}','403') "
                             "WHERE id=%s", (old_source["id"],))
            for job, source, diagnostic in (
                (new_job, new_source, new_diagnostic), (old_job, old_source, old_diagnostic),
            ):
                self.assertTrue(store.refresh_registration_diagnostic(
                    job, diagnostic=diagnostic, expected_registration_run=source,
                )["updated"])

        def current():
            row = store.get_registration_progress([new_job])[new_job]
            return store.get_task(row["operation_task_id"], include_events=False)

        initial = current()
        recent, old = sorted(initial["runs"], key=lambda run: run["run_no"], reverse=True)
        self.assertEqual(initial["diagnostic"]["scope"]["run_id"], str(recent["id"]))
        self.assertEqual(old["diagnostic"]["scope"]["run_id"], str(old["id"]))
        self.assertEqual("compat-older", old["diagnostic"]["scope"]["execution_id"])
        self.assertEqual("driver-older", old_source["execution_id"])

        def saved_revisions():
            return [(run["diagnostic_revision"], run["diagnostic_updated_at"])
                    for run in (store.get_run(old["id"]), store.get_run(recent["id"]))]

        initial_revisions = saved_revisions()
        self.assertEqual([1, 1], [rev for rev, _ in initial_revisions])
        for _ in range(2):
            store.sync_registration_job(old_job)
            store.sync_registration_job(new_job)
            actual = current()
            self.assertEqual(initial["diagnostic"], actual["diagnostic"])
            historical = next(run for run in actual["runs"] if run["id"] == old["id"])
            self.assertEqual(old["diagnostic"], historical["diagnostic"])
            self.assertEqual(initial_revisions, saved_revisions())
        self.assertEqual(original_error, record_fixtures.snapshot_registration_job(old_job)["error_message"])
        self.assertFalse(store.refresh_registration_diagnostic(
            old_job, diagnostic=old_diagnostic, expected_registration_run=old_source, expected_revision=1,
        )["updated"])
        with common._connect() as conn:
            conn.execute(f"UPDATE {common._table('registration_runs')} "
                         "SET result_summary=jsonb_set(result_summary,'{registration_diagnostics,http_status}','429') "
                         "WHERE id=%s", (old_source["id"],))
        detail = current()
        self.assertEqual("ready", detail["diagnostic_state"])
        historical = next(run for run in detail["runs"] if run["id"] == old["id"])
        self.assertEqual("ready", historical["diagnostic_state"])
        self.assertEqual(old["diagnostic"], historical["diagnostic"])
        self.assertEqual(1, store.get_run(old["id"])["diagnostic_revision"])



    def test_ordinary_sync_refreshes_changed_result_and_replays_without_new_revision(self):
        job, source, observation = self.make_terminal("changed-result")
        self.assertTrue(store.refresh_registration_diagnostic(
            job, diagnostic=observation, expected_registration_run=source,
        )["updated"])
        task_id = store.get_registration_progress([job])[job]["operation_task_id"]
        run_id = store.get_task(task_id, include_events=False)["last_run_id"]
        initial = store.get_run(run_id)
        store.sync_registration_job(job)
        self.assertEqual(initial["diagnostic"], store.get_run(run_id)["diagnostic"])
        self.assertEqual(initial["diagnostic_updated_at"], store.get_run(run_id)["diagnostic_updated_at"])

        record_fixtures.update_registration_job(job, {"status": "success", "error_message": ""})
        actual_observation = {"issues": [{"reason_code": "internal.storage"}]}
        actual_marker = registration_diagnostic_source(actual_observation, "protocol_oss_2")
        registration.finish_run(source["id"], status="success", result_summary={
            "success": True, "registration_diagnostic_source": actual_marker,
        })
        store.sync_registration_job(job)
        updated = store.get_run(run_id)
        self.assertEqual("success", updated["diagnostic"]["basis"]["terminal_status"])
        self.assertIsNone(updated["diagnostic"]["primary"])
        self.assertEqual(2, updated["diagnostic_revision"])
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT before_diagnostic,after_diagnostic FROM {common._table('operation_diagnostic_revisions')} "
                        "WHERE run_id=%s", (run_id,))
            audit, = cur.fetchall()
        self.assertEqual(initial["diagnostic"], audit["before_diagnostic"])
        self.assertEqual(updated["diagnostic"], audit["after_diagnostic"])
        store.sync_registration_job(job)
        replayed = store.get_run(run_id)
        self.assertEqual(updated["diagnostic"], replayed["diagnostic"])
        self.assertEqual(updated["diagnostic_revision"], replayed["diagnostic_revision"])
        self.assertEqual(updated["diagnostic_updated_at"], replayed["diagnostic_updated_at"])

        observed = {"issues": [{"reason_code": "internal.storage"}]}
        marker = registration_diagnostic_source(observed, "protocol_oss_2")
        finished = registration.finish_run(source["id"], status="success", result_summary={
            "success": True, "registration_diagnostic_source": marker,
        })
        expected_source = {key: finished[key] for key in ("id", "job_id", "attempt_id", "execution_id", "status", "result_summary")}
        expected_source["source"] = marker
        store.sync_registration_job(job)
        self.assertTrue(store.refresh_registration_diagnostic(
            job, diagnostic=observed, expected_registration_run=expected_source,
        )["updated"])
        with_actual = store.get_run(run_id)
        self.assertEqual(3, with_actual["diagnostic_revision"])
        self.assertEqual("internal.storage", with_actual["diagnostic"]["issues"][0]["reason_code"])
        self.assertFalse(store.refresh_registration_diagnostic(
            job, diagnostic=observed, expected_registration_run=expected_source,
        )["updated"])
        from core.storage.operations.diagnostic_revisions import prepare_diagnostic_proposal_cur, apply_diagnostic_correction_cur
        with common._connect() as conn, conn.cursor() as cur:
            manual = prepare_diagnostic_proposal_cur(
                cur, run_id=run_id, observation={"origin": "correction", "issues": [{"reason_code": "account.deactivated"}]},
                rule_id="verified_manual", reason="已核验人工补充",
            )
            self.assertEqual("applied", apply_diagnostic_correction_cur(
                cur, proposal=manual, change_key="registration-manual-proof",
            )["status"])
        saved_manual = store.get_run(run_id)
        self.assertFalse(store.refresh_registration_diagnostic(
            job, diagnostic=observed, expected_registration_run=expected_source,
        )["updated"])
        self.assertEqual(saved_manual["diagnostic"], store.get_run(run_id)["diagnostic"])

    def test_legacy_registration_terminal_statuses_can_record_diagnostics(self):
        for status in ("request_unknown", "manual_reconcile"):
            with self.subTest(status=status):
                job, source, diagnostic = self.make_terminal(status, status=status)
                self.assertTrue(store.refresh_registration_diagnostic(
                    job, diagnostic=diagnostic, expected_registration_run=source,
                )["updated"])
                row = store.get_registration_progress([job])[job]
                task = store.get_task(row["operation_task_id"], include_events=False)
                self.assertEqual(status, task["status"])
                self.assertEqual("ready", task["diagnostic_state"])
                self.assertEqual(status, task["diagnostic"]["basis"]["terminal_status"])
                self.assertEqual(status, record_fixtures.snapshot_registration_job(job)["status"])


    def test_batch_repair_first_writes_only_for_compatible_terminal_source(self):
        job, source, _ = self.make_terminal("repair-terminal", batch_id="repair-batch")
        progress = store.get_registration_progress([job])[job]
        task = store.get_task(progress["operation_task_id"], include_events=False)
        run_id = task["last_run_id"]
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_runs')} SET status='running' WHERE id=%s", (run_id,))
            cur.execute(f"UPDATE {common._table('operation_tasks')} SET status='running' WHERE id=%s", (task["id"],))
        projection._project_claimed_batch({
            "batch_id": task["batch_id"], "batch_source_system": "registration_batches",
        })

        repaired = store.get_task(task["id"], include_events=False)
        self.assertEqual("failed", repaired["status"])
        self.assertEqual("ready", repaired["diagnostic_state"])
        self.assertEqual("protocol_post_otp_transport_failed", repaired["diagnostic"]["primary"]["reason_code"])
        self.assertEqual(str(run_id), repaired["diagnostic"]["scope"]["run_id"])
        self.assertEqual("failed", registration.get_run(source["id"])["status"])
        self.assertEqual("合成原错误正文", records.get_row(records.JOBS, job)["error_message"])

    def test_history_preview_rejects_foreign_nested_registration_run_evidence(self):
        from psycopg.types.json import Jsonb
        from core.operations import diagnostic_maintenance

        job, source, _ = self.make_terminal("history-identity")
        operation = store.get_registration_progress([job])[job]
        task = store.get_task(operation["operation_task_id"], include_events=False)
        run_id = task["last_run_id"]
        facts = {"operation": "profile_submit", "failure_kind": "http_error", "failure_stage": "profile",
                 "http_status": 409, "auth_error": {"code": "invalid_state"}}
        for expected_run, expected_reason in ((source["id"], "account_create_invalid_state"),
                                               (999999999, "registration_resume_failure_diagnostics_missing")):
            summary = {"registration_diagnostics": {**facts, "scope": {
                "run_id": expected_run, "execution_id": source["execution_id"], "attempt_id": source["attempt_id"],
            }}}
            with common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {common._table('registration_runs')} SET result_summary=%s WHERE id=%s",
                            (Jsonb(summary), source["id"]))
            preview = diagnostic_maintenance.preview_diagnostics([str(run_id)], batch_key=f"history-scope-{expected_run}")
            proposal = preview["manifest"]["entries"][0]["proposal"]
            self.assertEqual(expected_reason, proposal["after_diagnostic"]["primary"]["reason_code"])
            self.assertIsNone(store.get_run(run_id)["diagnostic"])
