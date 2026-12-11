"""依赖调度、取消与终止。"""
from unittest.mock import patch
from core import account_task_store, operation_task_store
from core.storage import postgres as postgres_store
from core.storage.operations import runtime as operation_runtime
from core.operations import concurrency, task_gateway
from tests.operations.support_operation_store import OperationStoreFixture
from tests.support_settlement import install_native_settlement_fixture


class OperationTaskStoreTests(OperationStoreFixture):
    def test_dependency_drain_has_one_claim_owner_and_recovers_after_restart(self):
        install_native_settlement_fixture(self)
        parent_id = account_task_store.create_task(
            task_type="account_completion",
            account_id=None,
            email="dependency-parent@example.com",
            trigger="test",
        )
        child_id = account_task_store.create_task(
            task_type="token_refresh",
            account_id=None,
            email="dependency-parent@example.com",
            trigger="test",
        )
        dependency = operation_task_store.register_task_dependency(
            parent_source_system="account_action_tasks",
            parent_source_id=str(parent_id),
            child_source_system="account_action_tasks",
            child_source_id=str(child_id),
            dependency_type="account_completion",
            payload={"remaining_steps": ["plan_check"]},
        )
        operation_task_store.mark_task_dependency_ready(
            child_source_system="account_action_tasks",
            child_source_id=str(child_id),
            child_status="success",
            child_result={"ok": True},
        )

        # Startup drain is notification-only. It must not claim a row before
        # the persistent scanner gets ownership.
        with patch.object(operation_runtime, "claim_task_dependency", side_effect=AssertionError("drain claimed")):
            self.assertEqual(
                1,
                task_gateway.drain_ready_dependencies(limit=10, initialized=True),
            )

        handled: list[dict] = []
        task_gateway.set_dependency_ready_handler(lambda row: handled.append(row))
        try:
            self.assertEqual(1, task_gateway._dependency_tick())
            self.assertEqual(1, len(handled))
            self.assertEqual("running", handled[0]["status"])
            # A second tick sees no ready row and cannot claim the same child.
            self.assertEqual(0, task_gateway._dependency_tick())
        finally:
            task_gateway.set_dependency_ready_handler(None)
            for row in handled:
                self.assertTrue(concurrency.release_execution(row["_execution_context"]))
            operation_task_store.complete_task_dependency(int(dependency["id"]), success=True)

        stale = operation_task_store.register_task_dependency(
            parent_source_system="account_action_tasks",
            parent_source_id=str(parent_id),
            child_source_system="account_action_tasks",
            child_source_id=str(child_id + 1),
            dependency_type="account_completion",
            payload={},
        )
        operation_task_store.mark_task_dependency_ready(
            child_source_system="account_action_tasks",
            child_source_id=str(child_id + 1),
            child_status="success",
        )
        first_claim = operation_task_store.claim_task_dependency(int(stale["id"]))
        self.assertEqual(1, first_claim["attempts"])
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_task_dependencies')} "
                "SET updated_at=now() - interval '1 hour' WHERE id=%s",
                (int(stale["id"]),),
            )
        self.assertEqual(1, operation_task_store.recover_stale_task_dependencies())
        ready_again = operation_task_store.list_ready_task_dependencies()
        self.assertEqual(int(stale["id"]), int(ready_again[0]["id"]))
        second_claim = operation_task_store.claim_task_dependency(int(stale["id"]))
        self.assertEqual(2, second_claim["attempts"])
        operation_task_store.complete_task_dependency(int(stale["id"]), success=True)

    def test_running_cancel_uses_db_token_and_resource_ledger(self):
        account_id = self._seed_runtime_account("cancel@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="cancel@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])
        claimed = operation_task_store.claim_run(run_id, execution_id="worker-1", worker_pid=123)
        self.assertEqual("running", claimed["status"])
        lease = operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        self.assertTrue(lease)
        resource = operation_task_store.register_resource(
            run_id, resource_type="sms_activation", provider="test", external_id="activation-1",
        )
        cancelling = operation_task_store.request_run_cancel(run_id, reason="stop")
        self.assertEqual("cancelling", cancelling["status"])
        self.assertTrue(operation_task_store.is_run_cancel_requested(run_id, task["run"]["cancellation_token"]))
        self.assertTrue(operation_task_store.release_resource(resource["id"], state="cancelled"))
        operation_task_store.finish_run(run_id, status="cancelled", error="stop")
        detail = operation_task_store.get_task(int(task["id"]))
        self.assertEqual("cancelled", detail["status"])
        self.assertEqual("cancelled", detail["resources"][0]["state"])
        self.assertEqual(
            ["run.cancel_requested", "run.cancelled"],
            [event["event_type"] for event in detail["events"][-2:]],
        )

    def test_grizzly_cancel_receipt_releases_only_exact_resource(self):
        account_id = self._seed_runtime_account("grizzly-cancel@example.test")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="grizzly-cancel@example.test", trigger="test",
        )
        run_id = task["run"]["id"]
        operation_task_store.register_resource(
            run_id, resource_type="sms_activation", provider="other", external_id="other-only",
        )
        operation_task_store.register_resource(
            run_id, resource_type="other", provider="grizzly", external_id="to-cancel",
        )
        resource = operation_task_store.register_resource(
            run_id, resource_type="sms_activation", provider="grizzly", external_id="to-cancel",
        )
        operation_task_store.release_resource(resource["id"], state="cancel_pending")

        self.assertTrue(operation_task_store.confirm_grizzly_sms_cancellation("other-only", outcome="gone"))
        self.assertTrue(operation_task_store.confirm_grizzly_sms_cancellation("to-cancel", outcome="cancelled"))
        self.assertTrue(operation_task_store.confirm_grizzly_sms_cancellation("to-cancel", outcome="gone"))
        self.assertFalse(operation_task_store.release_resource(resource["id"], state="cancel_pending"))

        rows = {item["id"]: item for item in operation_task_store.get_task(task["id"])["resources"]}
        self.assertEqual(rows[resource["id"]]["state"], "released")
        self.assertIsNotNone(rows[resource["id"]]["released_at"])
        self.assertEqual(rows[resource["id"]]["detail"]["sms_cancellation_outcome"], "cancelled")
        self.assertEqual(sorted(item["state"] for item in rows.values()), ["acquired", "acquired", "released"])

    def test_grizzly_received_sms_protects_acquired_and_completed_resources(self):
        account_id = self._seed_runtime_account("grizzly-received@example.test")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="grizzly-received@example.test", trigger="test",
        )
        run_id = task["run"]["id"]
        acquired = operation_task_store.register_resource(
            run_id, resource_type="sms_activation", provider="grizzly", external_id="in-use",
        )
        completed = operation_task_store.register_resource(
            run_id, resource_type="sms_activation", provider="grizzly", external_id="finished",
        )
        operation_task_store.release_resource(completed["id"], state="completed")

        self.assertFalse(operation_task_store.confirm_grizzly_sms_cancellation("in-use", outcome="received"))
        self.assertTrue(operation_task_store.confirm_grizzly_sms_cancellation("finished", outcome="received"))
        self.assertFalse(operation_task_store.release_resource(completed["id"], state="cancel_pending"))
        operation_task_store.release_resource(acquired["id"], state="cancel_pending")
        self.assertTrue(operation_task_store.confirm_grizzly_sms_cancellation("in-use", outcome="received"))

        rows = {item["id"]: item for item in operation_task_store.get_task(task["id"])["resources"]}
        self.assertEqual(rows[acquired["id"]]["detail"]["sms_cancellation_outcome"], "received")
        self.assertEqual(rows[completed["id"]]["state"], "completed")

    def test_grizzly_cancel_receipt_rejects_duplicate_resource_identity(self):
        for index in range(2):
            email = f"grizzly-conflict-{index}@example.test"
            account_id = self._seed_runtime_account(email)
            task = operation_task_store.create_runtime_task(
                task_type="codex_retry", account_id=account_id, email=email, trigger="test",
            )
            operation_task_store.register_resource(
                task["run"]["id"], resource_type="sms_activation", provider="grizzly", external_id="duplicate",
            )

        with self.assertRaisesRegex(RuntimeError, "接码资源身份重复"):
            operation_task_store.confirm_grizzly_sms_cancellation("duplicate", outcome="cancelled")

    def test_terminate_queued_run_is_terminal_cancelled(self):
        account_id = self._seed_runtime_account("terminate-queued@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="terminate-queued@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])

        terminated = operation_task_store.terminate_run(run_id, reason="用户确认取消排队任务")

        self.assertEqual("cancelled", terminated["status"])
        self.assertEqual("用户确认取消排队任务", terminated["cancel_reason"])
        detail = operation_task_store.get_task(int(task["id"]))
        self.assertEqual("cancelled", detail["status"])
        self.assertEqual("complete", detail["current_stage"])
        self.assertEqual("run.cancelled", detail["events"][-1]["event_type"])

    def test_terminate_running_run_forces_terminal_state_and_reconciles_resources(self):
        account_id = self._seed_runtime_account("terminate-running@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="terminate-running@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])
        operation_task_store.claim_run(run_id, execution_id="orphaned-worker", worker_pid=123)
        operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        operation_task_store.register_resource(
            run_id, resource_type="sms_activation", provider="test", external_id="terminate-orphan",
        )

        terminated = operation_task_store.terminate_run(run_id, reason="用户确认终止孤儿任务")

        self.assertEqual("stopped", terminated["status"])
        self.assertEqual("用户确认终止孤儿任务", terminated["cancel_reason"])
        detail = operation_task_store.get_task(int(task["id"]))
        self.assertEqual("stopped", detail["status"])
        self.assertEqual("reconciliation_required", detail["resources"][0]["state"])
        self.assertEqual("stopped", detail["resources"][0]["detail"]["terminal_run_status"])
        self.assertEqual("run.stopped", detail["events"][-1]["event_type"])
        self.assertIsNone(operation_task_store.active_run_for_account(account_id))
