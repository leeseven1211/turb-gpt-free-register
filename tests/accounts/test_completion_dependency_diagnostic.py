"""补全首次等待与同一父 Run 的失败修订。"""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core import account_task_store
from core.operations import run_log, task_gateway

from core.accounts import completion_dependencies as continuations
from core.operations.diagnostics.adapters.aggregates import completion_observation, problem
from core.storage.operations import common, store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture


class CompletionDependencyDiagnosticTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(common._schema_name(), self.schema)
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        account_task_store.init()
        store.reset_ready()
        store.init()
        install_native_settlement_fixture(self)

    def test_exact_child_failure_updates_waiting_parent_once(self):
        parent = store.create_runtime_task(task_type="account_completion", account_id=None, email="", trigger="test",
                                           source_system="webui_runtime")
        child = store.create_runtime_task(task_type="token_refresh", account_id=None, email="", trigger="test")
        parent_id, run_id = parent["id"], parent["run"]["id"]
        child_id, child_run = child["id"], child["run"]["id"]
        summary = {"required_steps": ["password", "twofa", "refresh_at"],
                   "completed_steps": ["password", "twofa"], "awaiting_steps": ["refresh_at"]}
        observation = completion_observation(summary, status="partial_success")
        with patch.object(task_gateway, "_OPERATION_HANDLERS", {"account_completion": lambda context:
                task_gateway.OperationResult("partial_success", summary, diagnostic=observation)}):
            result = task_gateway._execute_operation_handler("account_completion", run_id)
        assert result["status"] == "partial_success"
        initial = store.get_run(run_id)
        assert initial["diagnostic_revision"] == 1
        assert initial["diagnostic"]["aggregate"]["counts"] == {
            "total": 3, "succeeded": 2, "failed": 0, "pending": 1}
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {common._table('operation_settlement_receipts')} WHERE run_id=%s", (run_id,))
            receipt = dict(cur.fetchone())
        assert receipt["actual_result"]["diagnostic_revision"] == 1
        store.finish_run(child_run, status="failed", result_summary={"cause_code": "network_dns_failed"},
                         diagnostic={"primary": problem("network_dns_failed", component="account")})
        dep = store.register_task_dependency(parent_source_system="webui_runtime", parent_source_id=str(parent_id),
            child_source_system=child["run"]["source_system"], child_source_id=str(child_id),
            dependency_type="account_completion", payload={"parent_run_id": run_id})
        dep = store.claim_task_dependency(dep["id"])
        assert dep["child_result"]["run_id"] == child_run
        continuations.handle_ready_completion_dependency(dep)
        revised = store.get_run(run_id)
        continuations.handle_ready_completion_dependency(dep)
        saved = store.get_run(run_id)
        assert saved["status"] == "partial_success"
        assert saved["diagnostic_revision"] == 2
        assert saved["diagnostic"] == revised["diagnostic"]
        assert saved["diagnostic"]["aggregate"]["counts"] == {
            "total": 3, "succeeded": 2, "failed": 1, "pending": 0}
        assert saved["diagnostic"]["aggregate"]["observed_outcome"] == "partial_success"
        assert saved["result_summary"]["completed_steps"] == ["password", "twofa"]
        assert saved["diagnostic"]["primary"]["reason_code"] == "network_dns_failed"
        assert saved["diagnostic"]["related_causes"][0]["run_id"] == str(child_run)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s",
                        (run_id,))
            assert cur.fetchone()["n"] == 1
            cur.execute(f"SELECT * FROM {common._table('operation_settlement_receipts')} WHERE run_id=%s", (run_id,))
            assert [dict(row) for row in cur.fetchall()] == [receipt]
