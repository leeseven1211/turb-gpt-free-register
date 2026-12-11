"""Run 重跑、代次间状态和活动任务防重用例。"""
from __future__ import annotations

import threading
from core.operations import task_gateway
from core.storage.operations import store as operation


class GatewayRetryCases:
    def test_request_unknown_is_retryable_as_a_new_run(self):
        completed = threading.Event()

        def handler(context):
            completed.set()
            return task_gateway.OperationResult.request_unknown(
                "synthetic remote write has no receipt",
                {"remote_write_started": True},
            )

        self._register("synthetic_unknown", handler, source_systems=("synthetic_service",))
        submission = task_gateway.submit_durable_operation(
            task_type="synthetic_unknown",
            account_id=None,
            email="unknown@example.test",
            source_system="synthetic_service",
            idempotency_key="unknown-request-1",
            dispatch=False,
        )
        self.assertFalse(submission["busy"])
        self.assertEqual(1, task_gateway.dispatch_registered_once(limit=10))
        self.assertTrue(completed.wait(5))
        run = self._wait_for_status(int(submission["run_id"]), {"attention_required"})
        self.assertEqual("request_unknown", run["result_summary"]["outcome"])
        self.assertTrue(run["result_summary"]["reconcile_required"])
        self.assertTrue(run["result_summary"]["execution_id"])
        task = operation.get_task(int(submission["task_id"]))
        self.assertEqual(
            [{"action": "retry", "label": "重新执行"}],
            task["next_actions"],
        )
        retry = operation.retry_runtime_task(int(submission["task_id"]), trigger="manual_retry")
        self.assertEqual(2, retry["run_no"])
        self.assertEqual(int(submission["task_id"]), retry["task_id"])

    def test_registration_resume_retry_can_override_unknown_fence(self):
        task = operation.create_runtime_task(
            task_type="registration_resume",
            account_id=None,
            email="registration-resume@example.test",
            source_system="webui_runtime",
            source_id="registration-resume-unknown",
        )
        operation.finish_run(
            int(task["run"]["id"]),
            status="attention_required",
            result_summary={"outcome": "request_unknown", "reconcile_required": True},
        )

        retry = operation.retry_runtime_task(int(task["id"]), trigger="manual_retry")

        self.assertEqual(2, retry["run_no"])
        self.assertEqual(int(task["id"]), retry["task_id"])
        self.assertEqual("queued", (operation.get_task(int(task["id"])) or {})["status"])

    def test_active_task_cannot_create_a_parallel_retry_run(self):
        task = operation.create_runtime_task(
            task_type="synthetic_active_retry",
            account_id=None,
            email="active-retry@example.test",
            source_system="synthetic_service",
            source_id="active-retry-1",
        )

        with self.assertRaisesRegex(ValueError, "任务仍在执行"):
            operation.retry_runtime_task(int(task["id"]), trigger="manual_retry")

        detail = operation.get_task(int(task["id"])) or {}
        self.assertEqual("queued", detail["status"])
        self.assertEqual([1], [run["run_no"] for run in detail["runs"]])

    def test_active_latest_run_cannot_be_bypassed_by_stale_task_projection(self):
        task = operation.create_runtime_task(
            task_type="synthetic_stale_active_retry",
            account_id=None,
            email="stale-active-retry@example.test",
            source_system="synthetic_service",
            source_id="stale-active-retry-1",
        )
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {operation._table('operation_tasks')} SET status='failed' WHERE id=%s",
                (int(task["id"]),),
            )

        with self.assertRaisesRegex(ValueError, "任务仍在执行"):
            operation.retry_runtime_task(int(task["id"]), trigger="manual_retry")

        detail = operation.get_task(int(task["id"])) or {}
        self.assertEqual([1], [run["run_no"] for run in detail["runs"]])

    def test_direct_terminal_write_preserves_unknown_and_allows_a_new_run(self):
        account_id = self._runtime_account("direct-pending@example.test")
        task = operation.create_runtime_task(
            task_type="synthetic_direct", account_id=account_id, email="direct-pending@example.test",
        )
        run_id = task["run"]["id"]
        operation.claim_run(run_id, execution_id="direct-worker", worker_pid=707)
        lease = operation.acquire_account_lease(account_id=account_id, run_id=run_id)
        operation.record_remote_intent(
            run_id, execution_id="direct-worker", lease_token=lease, action="synthetic_write",
        )
        result = operation.finish_run(
            run_id, execution_id="direct-worker", lease_token=lease, status="failed",
        )
        self.assertEqual("attention_required", result["status"])
        retry = operation.retry_runtime_task(task["id"], data={"remote_intent": {}})
        self.assertEqual(2, retry["run_no"])
        self.assertNotIn("remote_intent", retry["data"])

    def test_rejected_write_is_retryable_but_new_run_has_no_old_checkpoint(self):
        account_id = self._runtime_account("rejected-write@example.test")
        task = operation.create_runtime_task(
            task_type="synthetic_rejected", account_id=account_id, email="rejected-write@example.test",
        )
        run_id = task["run"]["id"]
        operation.claim_run(run_id, execution_id="rejected-worker", worker_pid=808)
        lease = operation.acquire_account_lease(account_id=account_id, run_id=run_id)
        operation.record_remote_intent(
            run_id, execution_id="rejected-worker", lease_token=lease, action="synthetic_write",
        )
        operation.record_remote_receipt(
            run_id, execution_id="rejected-worker", lease_token=lease, outcome="rejected",
        )
        operation.finish_run(
            run_id, execution_id="rejected-worker", lease_token=lease, status="failed",
        )
        retry = operation.retry_runtime_task(task["id"])
        self.assertEqual("queued", retry["status"])
        self.assertNotIn("remote_intent", retry["data"])
        self.assertNotIn("remote_receipt", retry["data"])
