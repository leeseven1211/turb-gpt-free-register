"""直接收口父 Run 时，诊断与原状态在同一业务事务内可见。"""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core import account_task_store
from core.operations import run_log
from core.storage import records
from core.storage.operations import common, registration_completion, runtime, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures


class ParentTerminalDiagnosticTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(self.schema, common._schema_name())
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        store.reset_ready()
        store.init()

    def create(self, task_type, **fields):
        return store.create_runtime_task(task_type=task_type, account_id=None, email="", **fields)

    def set_status(self, cur, task, status):
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s",
                    (status, task["run"]["id"]))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status=%s WHERE id=%s",
                    (status, task["id"]))

    def row(self, cur, task):
        cur.execute(f"SELECT * FROM {store._table('operation_runs')} WHERE id=%s", (task["run"]["id"],))
        return cur.fetchone()

    def assert_first_diagnostic(self, row, task, status):
        self.assertEqual(status, row["status"])
        self.assertEqual(1, row["diagnostic_revision"])
        diagnostic = row["diagnostic"]
        self.assertEqual(str(task["id"]), diagnostic["scope"]["task_id"])
        self.assertEqual(str(task["run"]["id"]), diagnostic["scope"]["run_id"])
        self.assertEqual(status, diagnostic["basis"]["terminal_status"])
        return diagnostic

    def test_coordinator_first_write_counts_do_not_assign_unbound_child_reason(self):
        parent = self.create("registration_resume", source_system="registration_chains")
        child = self.create("account_completion", parent_task_id=parent["id"])
        with store._connect() as conn, conn.cursor() as cur:
            self.assertEqual("waiting", runtime._reconcile_parent_task_cur(cur, parent["id"])["status"])
            self.assertEqual(0, self.row(cur, parent)["diagnostic_revision"])
            self.set_status(cur, child, "failed")
            cur.execute(f"UPDATE {store._table('operation_runs')} SET error_code='internal.storage' WHERE id=%s",
                        (child["run"]["id"],))
            runtime._reconcile_parent_task_cur(cur, parent["id"], child_task_id=child["id"])
            diagnostic = self.assert_first_diagnostic(self.row(cur, parent), parent, "partial_success")
            self.assertEqual(1, diagnostic["aggregate"]["counts"]["failed"])
            self.assertEqual("missing", diagnostic["primary"]["resolution"])
            self.assertEqual([], diagnostic["related_causes"])

    def test_completion_handoff_different_child_generation_keeps_evidence_gap(self):
        job_id = record_fixtures.create_registration_job({"status": "partial_success"})
        child = self.create("password_setup")
        parent = self.create("registration_resume", source_system="registration_chains",
                             data={"completion_handoff": {"task_id": child["id"], "run_id": 900000000}})
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table('operation_runs')} SET source_id=%s WHERE id=%s",
                        (str(job_id), parent["run"]["id"]))
            self.set_status(cur, child, "failed")
            cur.execute(f"UPDATE {store._table('operation_runs')} SET error_code='internal.storage' WHERE id=%s",
                        (child["run"]["id"],))
            result = registration_completion.reconcile(cur, parent["run"]["id"])
            self.assertEqual("partial_success", result["status"])
            row = self.row(cur, parent)
            self.assertEqual("internal.storage", row["error_code"])
            diagnostic = self.assert_first_diagnostic(row, parent, "partial_success")
            self.assertEqual("missing", diagnostic["primary"]["resolution"])
            self.assertEqual([], diagnostic["related_causes"])
            registration_completion.reconcile(cur, parent["run"]["id"])
            self.assertEqual(diagnostic, self.row(cur, parent)["diagnostic"])

    def test_bound_handoff_refreshes_saved_reason_when_child_result_changes(self):
        from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur

        job_id = record_fixtures.create_registration_job({"status": "partial_success"})
        child = self.create("password_setup")
        parent = self.create("registration_resume", source_system="registration_chains",
                             data={"completion_handoff": {"task_id": child["id"], "run_id": child["run"]["id"]}})
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table('operation_runs')} SET source_id=%s WHERE id=%s",
                        (str(job_id), parent["run"]["id"]))
            self.set_status(cur, child, "failed")
            cur.execute(f"UPDATE {store._table('operation_runs')} SET error_code='internal.storage' WHERE id=%s",
                        (child["run"]["id"],))
            registration_completion.reconcile(cur, parent["run"]["id"])
            first = self.assert_first_diagnostic(self.row(cur, parent), parent, "partial_success")
            cause, = first["related_causes"]
            self.assertEqual((str(child["id"]), str(child["run"]["id"]), "internal.storage"),
                             (cause["task_id"], cause["run_id"], cause["reason_code"]))
            sources = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=("registration_chains",))
            query = f"""SELECT {diagnostic_validity_sql(run_alias="r", sources=sources)} AS check
                       FROM {store._table('operation_runs')} r WHERE r.id=%s"""
            cur.execute(query, (parent["run"]["id"],))
            self.assertEqual("ready", cur.fetchone()["check"]["state"])
            cur.execute(f"UPDATE {store._table('operation_runs')} SET error_code='account.deactivated' WHERE id=%s",
                        (child["run"]["id"],))
            registration_completion.reconcile(cur, parent["run"]["id"])
            row = self.row(cur, parent)
            self.assertEqual(2, row["diagnostic_revision"])
            cause, = row["diagnostic"]["related_causes"]
            self.assertEqual("account.deactivated", cause["reason_code"])
            cur.execute(query, (parent["run"]["id"],))
            self.assertEqual("ready", cur.fetchone()["check"]["state"])
            cur.execute(f"SELECT before_diagnostic FROM {store._table('operation_diagnostic_revisions')} WHERE run_id=%s",
                        (parent["run"]["id"],))
            self.assertEqual(first, cur.fetchone()["before_diagnostic"])
            registration_completion.reconcile(cur, parent["run"]["id"])
            self.assertEqual(2, self.row(cur, parent)["diagnostic_revision"])
            from core.storage.operations.diagnostic_revisions import prepare_diagnostic_proposal_cur, apply_diagnostic_correction_cur
            proposal = prepare_diagnostic_proposal_cur(
                cur, run_id=parent["run"]["id"], observation={"primary": {"reason_code": "internal.storage"}},
                rule_id="verified_manual", reason="已核验人工更正",
            )
            self.assertEqual("applied", apply_diagnostic_correction_cur(
                cur, proposal=proposal, change_key="manual-completion-proof",
            )["status"])
            corrected = self.row(cur, parent)
            registration_completion.reconcile(cur, parent["run"]["id"])
            self.assertEqual(corrected["diagnostic"], self.row(cur, parent)["diagnostic"])
            self.assertEqual(corrected["diagnostic_revision"], self.row(cur, parent)["diagnostic_revision"])

    def test_confirmed_followup_first_write_keeps_original_job_and_bound_run(self):
        account = record_fixtures.create_account({"email": "fixture@example.test", "access_token": "fixture"})
        flags = dict.fromkeys(("password_enabled", "plan_check_enabled", "twofa_enabled", "codex_enabled"), False)
        job_id = record_fixtures.create_registration_job({"status": "partial_success", "account_id": account,
                                                   "config_snapshot": flags})
        parent = self.create("registration_resume", source_system="registration_jobs")
        child = self.create("account_completion", parent_task_id=parent["id"], data={"source_job_id": job_id})
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table('operation_runs')} SET source_id=%s WHERE id=%s",
                        (str(job_id), parent["run"]["id"]))
            self.set_status(cur, parent, "partial_success")
            from core.storage.operations.diagnostics import write_terminal_diagnostic_cur
            before = write_terminal_diagnostic_cur(
                cur, run=self.row(cur, parent), observation={"primary": {"reason_code": "internal.storage"}},
                legacy={}, include_legacy=False,
            )
            self.set_status(cur, child, "success")
            self.assertTrue(registration_completion.reconcile_parent_registration_job_for_child(
                cur, child["id"], child_run_id=child["run"]["id"]))
            row = self.row(cur, parent)
            self.assertEqual(child["run"]["id"], row["result_summary"]["registration_followup_completed"]["child_run_id"])
            self.assertEqual("success", row["diagnostic"]["basis"]["terminal_status"])
            self.assertIsNone(row["diagnostic"]["primary"])
            self.assertEqual(2, row["diagnostic_revision"])
            cur.execute(f"SELECT before_diagnostic FROM {store._table('operation_diagnostic_revisions')} WHERE run_id=%s",
                        (parent["run"]["id"],))
            self.assertEqual(before["diagnostic"], cur.fetchone()["before_diagnostic"])
            conn.rollback()
        self.assertEqual("partial_success", record_fixtures.snapshot_registration_job(job_id)["status"])
        self.assertEqual(0, store.get_run(parent["run"]["id"])["diagnostic_revision"])


def test_unbound_parent_ignores_copied_legacy_reason_but_keeps_its_source_token():
    from unittest.mock import Mock
    from core.storage.operations.diagnostics import prepare_diagnostic_cur

    cur = Mock()
    cur.fetchone.return_value = {
        "task_type": "registration_resume", "attempt_id": None, "token": "stored-source",
        "summary": {"cause_code": "internal.storage"}, "error_message": "数据库写入失败",
    }
    run = {"id": 29, "task_id": 8, "run_uuid": "observed-run", "source_system": "registration_chains",
           "status": "partial_success", "error_code": "internal.storage"}
    result = prepare_diagnostic_cur(
        cur, run=run, observation={"primary": {"reason_code": "task_failure_diagnostics_missing"}},
        legacy=run, include_legacy=False)
    assert result["primary"]["resolution"] == "missing"
    assert result["basis"]["source_token"] == "stored-source"
