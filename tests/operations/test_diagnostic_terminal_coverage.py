"""直接收口父 Run 时，诊断与原状态在同一业务事务内可见。"""
from tests.storage_support import internal_diagnostic_probes as probes
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core import account_task_store
from core.operations import run_log
from core.storage.operations import common, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_terminal_diagnostics as fixture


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
        with fixture.terminal_scope() as work:
            self.assertEqual("waiting", work.reconcile_parent(parent)["status"])
            self.assertEqual(0, work.run_snapshot(parent)["diagnostic_revision"])
            work.set_status(child, "failed")
            work.set_run_error(child, "internal.storage")
            work.reconcile_parent(parent, child=child)
            diagnostic = self.assert_first_diagnostic(work.run_snapshot(parent), parent, "partial_success")
            self.assertEqual(1, diagnostic["aggregate"]["counts"]["failed"])
            self.assertEqual("missing", diagnostic["primary"]["resolution"])
            self.assertEqual([], diagnostic["related_causes"])

    def test_completion_handoff_different_child_generation_keeps_evidence_gap(self):
        job_id = record_fixtures.create_registration_job({"status": "partial_success"})
        child = self.create("password_setup")
        parent = self.create("registration_resume", source_system="registration_chains",
                             data={"completion_handoff": {"task_id": child["id"], "run_id": 900000000}})
        with fixture.terminal_scope() as work:
            work.bind_registration_source(parent, job_id)
            work.set_status(child, "failed")
            work.set_run_error(child, "internal.storage")
            result = work.reconcile_registration(parent)
            self.assertEqual("partial_success", result["status"])
            row = work.run_snapshot(parent)
            self.assertEqual("internal.storage", row["error_code"])
            diagnostic = self.assert_first_diagnostic(row, parent, "partial_success")
            self.assertEqual("missing", diagnostic["primary"]["resolution"])
            self.assertEqual([], diagnostic["related_causes"])
            work.reconcile_registration(parent)
            self.assertEqual(diagnostic, work.run_snapshot(parent)["diagnostic"])

    def test_bound_handoff_refreshes_saved_reason_when_child_result_changes(self):
        job_id = record_fixtures.create_registration_job({"status": "partial_success"})
        child = self.create("password_setup")
        parent = self.create("registration_resume", source_system="registration_chains",
                             data={"completion_handoff": {"task_id": child["id"], "run_id": child["run"]["id"]}})
        with fixture.terminal_scope() as work:
            work.bind_registration_source(parent, job_id)
            work.set_status(child, "failed")
            work.set_run_error(child, "internal.storage")
            work.reconcile_registration(parent)
            first = self.assert_first_diagnostic(work.run_snapshot(parent), parent, "partial_success")
            cause, = first["related_causes"]
            self.assertEqual((str(child["id"]), str(child["run"]["id"]), "internal.storage"),
                             (cause["task_id"], cause["run_id"], cause["reason_code"]))
            self.assertEqual("ready", work.validity(parent))
            work.set_run_error(child, "account.deactivated")
            work.reconcile_registration(parent)
            row = work.run_snapshot(parent)
            self.assertEqual(2, row["diagnostic_revision"])
            cause, = row["diagnostic"]["related_causes"]
            self.assertEqual("account.deactivated", cause["reason_code"])
            self.assertEqual("ready", work.validity(parent))
            self.assertEqual(first, work.prior_diagnostic(parent))
            work.reconcile_registration(parent)
            self.assertEqual(2, work.run_snapshot(parent)["diagnostic_revision"])
            self.assertEqual("applied", work.apply_manual_correction(parent)["status"])
            corrected = work.run_snapshot(parent)
            work.reconcile_registration(parent)
            self.assertEqual(corrected["diagnostic"], work.run_snapshot(parent)["diagnostic"])
            self.assertEqual(corrected["diagnostic_revision"], work.run_snapshot(parent)["diagnostic_revision"])

    def test_confirmed_followup_first_write_keeps_original_job_and_bound_run(self):
        account = record_fixtures.create_account({"email": "fixture@example.test", "access_token": "fixture"})
        flags = dict.fromkeys(("password_enabled", "plan_check_enabled", "twofa_enabled", "codex_enabled"), False)
        job_id = record_fixtures.create_registration_job({"status": "partial_success", "account_id": account,
                                                   "config_snapshot": flags})
        parent = self.create("registration_resume", source_system="registration_jobs")
        child = self.create("account_completion", parent_task_id=parent["id"], data={"source_job_id": job_id})
        with fixture.terminal_scope() as work:
            work.bind_registration_source(parent, job_id)
            work.set_status(parent, "partial_success")
            before = work.write_initial_diagnostic(parent)
            work.set_status(child, "success")
            self.assertTrue(work.reconcile_followup(child))
            row = work.run_snapshot(parent)
            self.assertEqual(child["run"]["id"], row["result_summary"]["registration_followup_completed"]["child_run_id"])
            self.assertEqual("success", row["diagnostic"]["basis"]["terminal_status"])
            self.assertIsNone(row["diagnostic"]["primary"])
            self.assertEqual(2, row["diagnostic_revision"])
            self.assertEqual(before["diagnostic"], work.prior_diagnostic(parent))
            work.discard_terminal_changes()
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
    result = probes.prepare_diagnostic(
        cur, run=run, observation={"primary": {"reason_code": "task_failure_diagnostics_missing"}},
        legacy=run, include_legacy=False)
    assert result["primary"]["resolution"] == "missing"
    assert result["basis"]["source_token"] == "stored-source"
