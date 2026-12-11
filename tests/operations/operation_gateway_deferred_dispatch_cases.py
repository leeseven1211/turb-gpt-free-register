"""延后执行、释放租约、取消及扫描排队顺序用例。"""
from __future__ import annotations

from unittest.mock import patch
from core.operations import task_gateway
from core.storage.operations import store as operation


class GatewayDeferredDispatchCases:
    def test_defer_reuses_run_preserves_remote_intent_and_releases_lease(self):
        account_id = self._runtime_account("deferred@example.test")
        seen = {}

        def handler(context):
            with context.lease():
                context.remote_request_started("fixture_remote_write")
                context.defer(delay_seconds=30, reason="等待原单", data={
                    "continuation_pending": True,
                    "workbench_action": "sync_status",
                    "provider_job_run_id": context.run_id,
                    "job_secret": "不得写入公开运行数据",
                })
                seen["deferred"] = context.deferred

        self._register("synthetic_defer", handler)
        submitted = task_gateway.submit_durable_operation(
            task_type="synthetic_defer", account_id=account_id,
            email="deferred@example.test", dispatch=False,
        )
        run_id = int(submitted["run_id"])
        result = task_gateway._execute_operation_handler("synthetic_defer", run_id)
        run = operation.get_run(run_id)
        task = operation.get_task(int(submitted["task_id"]))
        self.assertEqual("deferred", result["status"])
        self.assertTrue(seen["deferred"])
        self.assertEqual("queued", run["status"])
        self.assertIsNone(run["completed_at"])
        self.assertEqual("remote_sync", run["progress_stage"])
        self.assertEqual("fixture_remote_write", run["data"]["remote_intent"]["action"])
        self.assertTrue(run["data"]["continuation_pending"])
        self.assertNotIn("job_secret", run["data"])
        self.assertEqual(run_id, task["last_run_id"])
        self.assertEqual(1, len(task["runs"]))
        self.assertIsNone(operation.claim_run(run_id, execution_id="too-early", worker_pid=90))
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) AS n FROM {operation._table('account_operation_leases')} WHERE run_id=%s", (run_id,))
            self.assertEqual(0, cur.fetchone()["n"])

    def test_defer_does_not_report_a_terminal_email_auth_result(self):
        from contextlib import contextmanager

        results = []

        @contextmanager
        def auth_session(_email):
            yield type("Session", (), {"set_result": lambda _self, result: results.append(result)})()

        def handler(context):
            context.defer(delay_seconds=1, reason="等待续查")

        self._register("synthetic_defer_auth", handler)
        submitted = task_gateway.submit_durable_operation(
            task_type="synthetic_defer_auth", account_id=None,
            email="deferred-auth@example.test", dispatch=False,
        )
        with patch("core.auth.email_guard.email_auth_session", auth_session):
            result = task_gateway._execute_operation_handler("synthetic_defer_auth", int(submitted["run_id"]))
        self.assertEqual("deferred", result["status"])
        self.assertEqual([], results)

    def test_defer_rejects_expired_lease_and_cancel_wins(self):
        account_id = self._runtime_account("deferred-fence@example.test")
        task = operation.create_runtime_task(task_type="synthetic_defer_fence", account_id=account_id,
                                            email="deferred-fence@example.test")
        run_id = int(task["run"]["id"])
        operation.claim_run(run_id, execution_id="current", worker_pid=91)
        lease = operation.acquire_account_lease(account_id=account_id, run_id=run_id)
        with self.assertRaises(PermissionError):
            operation.requeue_claimed_run(run_id, execution_id="old", lease_token=lease,
                                         reason="过期执行", data={"continuation_pending": True})
        with self.assertRaises(PermissionError):
            operation.requeue_claimed_run(run_id, execution_id="current", reason="缺少租约",
                                         data={"continuation_pending": True})
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {operation._table('account_operation_leases')} SET expires_at=now()-interval '1 minute' WHERE run_id=%s", (run_id,))
        with self.assertRaises(PermissionError):
            operation.requeue_claimed_run(run_id, execution_id="current", lease_token=lease,
                                         reason="过期租约", data={"continuation_pending": True})
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {operation._table('account_operation_leases')} WHERE run_id=%s", (run_id,))
        with self.assertRaises(PermissionError):
            operation.requeue_claimed_run(run_id, execution_id="current", reason="丢失租约",
                                         data={"continuation_pending": True})
        operation.request_run_cancel(run_id)
        self.assertIsNone(operation.requeue_claimed_run(
            run_id, execution_id="current", lease_token=lease, reason="取消优先",
            data={"continuation_pending": True},
        ))
        self.assertEqual("cancelling", operation.get_run(run_id)["status"])

    def test_requeued_coordinator_yields_to_child_already_waiting_at_scan_limit(self):
        def create(task_type):
            return operation.create_runtime_task(task_type=task_type, account_id=None, email="")["run"]["id"]

        coordinator = create("team_join")
        child = create("team_accept")
        operation.claim_run(coordinator, execution_id="first", worker_pid=91)
        operation.requeue_claimed_run(coordinator, execution_id="first",
                                      reason="executor_submit_failed", delay_seconds=0)

        def first_ready():
            return operation.list_dispatchable_runs(limit=1, task_types=("team_join", "team_accept"))[0]["id"]

        self.assertEqual(child, first_ready())
        operation.claim_run(child, execution_id="second", worker_pid=91)
        self.assertEqual(coordinator, first_ready())

    def test_ready_retry_precedes_fresh_arrival_of_same_type(self):
        def create():
            return operation.create_runtime_task(task_type="team_join", account_id=None, email="")["run"]["id"]

        coordinator = create()
        operation.claim_run(coordinator, execution_id="first", worker_pid=91)
        operation.requeue_claimed_run(coordinator, execution_id="first", reason="waiting_child", delay_seconds=0)
        create()
        rows = operation.list_dispatchable_runs(limit=1, task_types=("team_join",))
        self.assertEqual(coordinator, rows[0]["id"])
