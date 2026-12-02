"""取消和进程恢复的诊断保留旧状态与回执策略。"""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core import account_task_store
from core.operations import run_log
from core.storage.operations import common, runtime, store
from tests.support_pg import PostgresTestCase


def test_manual_termination_passes_only_a_separate_control_observation():
    with patch.object(runtime, "finish_run", return_value={"status": "stopped"}) as finish:
        assert runtime.terminate_run(17, reason="用户停止") == {"status": "stopped"}
    args = finish.call_args.kwargs
    assert args["force_terminate"] is True
    assert args["status"] == "stopped"
    assert args["result_summary"] == {"termination": "manual", "forced": True, "cancel_reason": "用户停止"}
    assert args["diagnostic"]["primary"]["reason_code"] == "user.interrupted"
    assert args["diagnostic"]["primary"]["location"] is None


class ControlDiagnosticTests(PostgresTestCase):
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
        account_task_store.init()

    def create(self):
        return store.create_runtime_task(task_type="live_check", account_id=None, email="")

    def test_queued_cancel_diagnoses_control_without_request_facts(self):
        task = self.create()
        cancelled = store.request_run_cancel(task["run"]["id"], reason="用户取消")
        self.assertEqual("cancelled", cancelled["status"])
        self.assertEqual(1, cancelled["diagnostic_revision"])
        self.assertEqual("user.interrupted", cancelled["diagnostic"]["primary"]["reason_code"])
        self.assertEqual([], cancelled["diagnostic"]["actions"])
        again = store.request_run_cancel(task["run"]["id"], reason="再次取消")
        self.assertEqual(cancelled["diagnostic"], again["diagnostic"])

    def test_active_cancel_remains_nonterminal_without_a_fabricated_failure(self):
        task = self.create()
        run_id = task["run"]["id"]
        store.claim_run(run_id, execution_id="control-execution", worker_pid=123)
        cancelling = store.request_run_cancel(run_id)
        self.assertEqual("cancelling", cancelling["status"])
        self.assertIsNone(cancelling["diagnostic"])
        self.assertEqual(0, cancelling["diagnostic_revision"])

    def test_restart_keeps_interrupted_state_and_retry_action_with_control_reason(self):
        from core.storage.operations import recovery

        task = self.create()
        run_id = task["run"]["id"]
        with common._connect() as conn:
            conn.execute(f"UPDATE {common._table('operation_runs')} SET status='running', "
                         "heartbeat_at=now()-interval '1 hour' WHERE id=%s", (run_id,))
        recovery.recover_interrupted_runtime_runs(stale_after_seconds=60)
        row = store.get_run(run_id)
        self.assertEqual("interrupted", row["status"])
        self.assertEqual(1, row["diagnostic_revision"])
        self.assertEqual("worker_interrupted", row["diagnostic"]["primary"]["reason_code"])
        self.assertEqual("control", row["diagnostic"]["primary"]["category"])
        self.assertEqual([{"action": "retry", "label": "重新执行"}], store.get_task(task["id"])["next_actions"])
