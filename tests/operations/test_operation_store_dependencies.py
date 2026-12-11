"""批次及父子依赖的状态和恢复。"""
from unittest.mock import patch
from psycopg.errors import DeadlockDetected
from core import account_task_store, operation_task_store
from core.storage import postgres as postgres_store
from core.storage.operations import store as operation
from core.storage.operations import projection as operation_projection
from tests.operations.support_operation_store import OperationStoreFixture


class OperationTaskStoreTests(OperationStoreFixture):
    def test_finish_task_persists_partial_success_as_terminal_status(self):
        task_id = account_task_store.create_task(
            task_type="account_completion",
            account_id=None,
            email="partial@example.com",
            trigger="manual",
        )
        account_task_store.start_task(task_id, message="开始补全")
        account_task_store.finish_task(
            task_id,
            status="partial_success",
            message="密码/2FA 已完成，套餐查询待重试",
            result_summary={"pending_steps": ["plan_check"]},
        )

        stored = account_task_store.get_task(task_id)
        self.assertEqual("partial_success", stored["status"])
        self.assertEqual("run.partial_success", stored["events"][-1]["event_type"])

    def test_batch_accounts_for_items_rejected_before_run_creation(self):
        account_id = self._seed_runtime_account("batch@example.com")
        batch = operation_task_store.create_runtime_batch(
            batch_type="codex_retry", title="batch", requested_count=2, trigger="test",
        )
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="batch@example.com", trigger="test",
            batch_id=int(batch["id"]), batch_ordinal=1,
        )
        operation_task_store.set_runtime_batch_skipped(
            int(batch["id"]), [{"id": 999, "reason": "账号不存在"}],
        )
        operation_task_store.finish_run(int(task["run"]["id"]), status="success")
        refreshed = next(item for item in operation_task_store.list_batches() if item["id"] == batch["id"])
        self.assertEqual(2, refreshed["requested_count"])
        self.assertEqual(1, refreshed["success_count"])
        self.assertEqual(1, refreshed["skipped_count"])
        self.assertEqual("partial_success", refreshed["status"])

    def test_projection_write_retries_a_deadlock_with_bounded_backoff(self):
        calls = []

        def write_once():
            calls.append(len(calls) + 1)
            if len(calls) == 1:
                raise DeadlockDetected("deadlock")
            return "written"

        with patch.object(operation_projection.time, "sleep") as sleep:
            result = operation._run_projection_write_with_retry(write_once, operation_name="test")

        self.assertEqual("written", result)
        self.assertEqual([1, 2], calls)
        sleep.assert_called_once()

    def test_batch_counts_one_effective_root_after_child_retry(self):
        batch = operation_task_store.create_runtime_batch(
            batch_type="registration", title="registration", requested_count=1, trigger="test",
        )
        parent = operation_task_store.create_runtime_task(
            task_type="registration", account_id=None, email="root@example.com",
            trigger="test", batch_id=int(batch["id"]), batch_ordinal=1,
        )
        operation_task_store.finish_run(
            int(parent["run"]["id"]), status="partial_success", message="首次线路失败",
        )
        child = operation_task_store.create_runtime_task(
            task_type="registration_resume", account_id=None, email="root@example.com",
            trigger="manual_retry", batch_id=int(batch["id"]),
            parent_task_id=int(parent["id"]),
        )
        operation_task_store.finish_run(
            int(child["run"]["id"]), status="success", message="续跑成功",
        )

        refreshed = next(item for item in operation_task_store.list_batches() if item["id"] == batch["id"])
        self.assertEqual(1, refreshed["requested_count"])
        self.assertEqual(1, refreshed["success_count"])
        self.assertEqual(0, refreshed["partial_count"])
        self.assertEqual(0, refreshed["failed_count"])

    def test_child_terminal_state_advances_waiting_parent(self):
        parent = operation_task_store.create_runtime_task(
            task_type="account_completion", account_id=None, email="parent@example.com",
            trigger="test", resource_family="completion_coordinator",
        )
        child = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=None, email="parent@example.com",
            trigger="test", parent_task_id=int(parent["id"]), resource_family="openai_interactive",
        )

        waiting = operation_task_store.get_task(int(parent["id"]))
        self.assertEqual("waiting", waiting["status"])
        self.assertEqual("waiting", waiting["runs"][0]["status"])
        self.assertIsNone(operation_task_store.active_run_for_account(1))

        operation_task_store.finish_run(int(child["run"]["id"]), status="success")
        completed = operation_task_store.get_task(int(parent["id"]))
        self.assertEqual("success", completed["status"])
        self.assertEqual("success", completed["runs"][0]["status"])
        self.assertEqual("task.children_reconciled", completed["events"][-1]["event_type"])

    def test_deactivated_native_child_marks_parent_deactivated_without_retry(self):
        parent = operation_task_store.create_runtime_task(
            task_type="account_completion", account_id=None, email="parent-deactivated@example.test",
            trigger="test", resource_family="completion_coordinator",
        )
        child = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=None, email="parent-deactivated@example.test",
            trigger="test", parent_task_id=int(parent["id"]), resource_family="openai_interactive",
        )

        operation_task_store.finish_run(
            int(child["run"]["id"]),
            status="deactivated",
            result_summary={"status": "deactivated"},
        )

        completed = operation_task_store.get_task(int(parent["id"]))
        self.assertEqual("deactivated", completed["status"])
        self.assertEqual("account_deactivated", completed["target_status"])
        self.assertEqual([], completed["next_actions"])
        self.assertEqual("deactivated", completed["runs"][0]["status"])

    def test_deactivated_dependency_callback_marks_parent_without_retry(self):
        parent = operation_task_store.create_runtime_task(
            task_type="account_completion", account_id=None, email="dependency-deactivated@example.test",
            trigger="test", resource_family="completion_coordinator",
        )

        operation_task_store.apply_task_dependency_result(
            parent_source_system="webui_runtime",
            parent_source_id=str(parent["id"]),
            child_status="deactivated",
            child_result={"status": "deactivated", "reason": "account_deactivated"},
        )

        completed = operation_task_store.get_task(int(parent["id"]))
        self.assertEqual("deactivated", completed["status"])
        self.assertEqual("account_deactivated", completed["target_status"])
        self.assertEqual([], completed["next_actions"])
        self.assertEqual("deactivated", completed["runs"][0]["status"])

    def test_retrying_terminal_child_returns_parent_to_waiting(self):
        parent = operation_task_store.create_runtime_task(
            task_type="account_completion", account_id=None, email="retry-child-parent@example.test",
            trigger="test", resource_family="completion_coordinator",
        )
        child = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=None, email="retry-child-parent@example.test",
            trigger="test", parent_task_id=int(parent["id"]), resource_family="openai_interactive",
        )
        operation_task_store.finish_run(
            int(child["run"]["id"]), status="failed", error="temporary child failure",
        )
        terminal_parent = operation_task_store.get_task(int(parent["id"]))
        self.assertEqual("partial_success", terminal_parent["status"])

        operation_task_store.retry_runtime_task(int(child["id"]), trigger="manual_retry")

        waiting_parent = operation_task_store.get_task(int(parent["id"]))
        self.assertEqual("waiting", waiting_parent["status"])
        self.assertEqual([], waiting_parent["next_actions"])
        self.assertEqual(["partial_success", "waiting"], [run["status"] for run in waiting_parent["runs"]])
        self.assertEqual(2, len(waiting_parent["runs"]))
        self.assertEqual("waiting", waiting_parent["runs"][-1]["status"])
        with self.assertRaisesRegex(ValueError, "任务仍在执行"):
            operation_task_store.retry_runtime_task(int(parent["id"]), trigger="manual_retry")

    def test_waiting_parent_does_not_compete_with_same_account_child_retry(self):
        account_id = self._seed_runtime_account("same-family-parent@example.test")
        parent = operation_task_store.create_runtime_task(
            task_type="account_completion", account_id=account_id,
            email="same-family-parent@example.test", trigger="test",
            resource_family="openai_interactive",
        )
        operation_task_store.finish_run(int(parent["run"]["id"]), status="partial_success")
        child = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=account_id,
            email="same-family-parent@example.test", trigger="test",
            parent_task_id=int(parent["id"]), resource_family="openai_interactive",
        )
        self.assertEqual("waiting", operation_task_store.get_task(int(parent["id"]))["status"])
        operation_task_store.finish_run(int(child["run"]["id"]), status="failed", error="temporary failure")

        retried = operation_task_store.retry_runtime_task(int(child["id"]), trigger="manual_retry")

        self.assertEqual("queued", retried["status"])
        parent_detail = operation_task_store.get_task(int(parent["id"]))
        self.assertEqual("waiting", parent_detail["status"])
        self.assertEqual("waiting", parent_detail["runs"][-1]["status"])

    def test_restart_reconciles_interrupted_native_child_to_parent(self):
        parent = operation_task_store.create_runtime_task(
            task_type="account_completion", account_id=None, email="restart-parent@example.com",
            trigger="test", resource_family="completion_coordinator",
        )
        child = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=None, email="restart-parent@example.com",
            trigger="test", parent_task_id=int(parent["id"]), resource_family="openai_interactive",
        )
        child_run_id = int(child["run"]["id"])
        operation_task_store.claim_run(child_run_id, execution_id="crashed-worker", worker_pid=987)
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_runs')} "
                "SET heartbeat_at=now() - interval '1 hour' WHERE id=%s",
                (child_run_id,),
            )

        self.assertEqual(1, operation_task_store.recover_interrupted_runtime_runs())
        recovered_parent = operation_task_store.get_task(int(parent["id"]))
        recovered_child = operation_task_store.get_task(int(child["id"]))
        self.assertEqual("partial_success", recovered_parent["status"])
        self.assertEqual("interrupted", recovered_child["status"])
