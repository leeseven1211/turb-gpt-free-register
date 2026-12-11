# -*- coding: utf-8 -*-
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch


from core.accounts import completion_execution
from webui import runtime
from tests.webui.webui_runtime_fixture import WebUIRuntimeFixture


class WebUIRuntimeCompletionDependencyTests(WebUIRuntimeFixture, unittest.TestCase):
    def test_completion_dependency_worker_uses_scanner_claim_without_reclaiming(self):
        dependency = {
            "id": 301,
            "parent_source_system": "webui_runtime",
            "parent_source_id": "401",
            "child_source_system": "live_check_service",
            "child_source_id": "child-1",
            "child_status": "success",
            "payload": {
                "remaining_steps": ["password"],
                "settings": {"password_enabled": True},
                "result_summary": {"awaiting_steps": ["refresh_at"]},
            },
        }
        with (
            patch.object(
                runtime.operation_task_store,
                "get_task",
                return_value={"id": 401, "status": "partial_success"},
            ),
            patch.object(
                runtime.operation_task_store,
                "retry_runtime_task",
                return_value={"id": 402},
            ) as retry,
            patch.object(runtime.operation_task_store, "complete_task_dependency") as complete,
            patch.object(runtime.operation_task_store, "claim_task_dependency") as claim,
            patch.object(runtime.task_gateway, "notify_dispatch") as notify,
        ):
            runtime._handle_ready_completion_dependency(dependency)

        claim.assert_not_called()
        retry.assert_called_once()
        self.assertEqual(401, retry.call_args.args[0])
        self.assertEqual("dependency_resume", retry.call_args.kwargs["trigger"])
        complete.assert_called_once_with(301, success=True)
        notify.assert_called_once()

    def test_completion_dependency_deactivated_child_does_not_offer_parent_retry(self):
        dependency = {
            "id": 302,
            "parent_source_system": "webui_runtime",
            "parent_source_id": "402",
            "child_status": "deactivated",
            "child_result": {"status": "deactivated", "message": "账号已废"},
            "payload": {},
        }
        with (
            patch.object(
                runtime.operation_task_store,
                "get_task",
                return_value={"id": 402, "status": "waiting"},
            ),
            patch.object(
                runtime.operation_task_store,
                "apply_task_dependency_result",
                return_value={"id": 402, "status": "deactivated", "next_actions": []},
            ) as apply_result,
            patch.object(runtime.operation_task_store, "complete_task_dependency") as complete,
            patch.object(runtime.operation_task_store, "retry_runtime_task") as retry,
        ):
            runtime._handle_ready_completion_dependency(dependency)

        apply_result.assert_called_once_with(
            parent_source_system="webui_runtime",
            parent_source_id="402",
            child_status="deactivated",
            dependency_id=302,
            child_result={"status": "deactivated", "message": "账号已废"},
        )
        complete.assert_called_once_with(302, success=True)
        retry.assert_not_called()

    def test_completion_dependency_failed_child_keeps_failure_context(self):
        dependency = {
            "id": 303,
            "parent_source_system": "account_action_tasks",
            "parent_source_id": "403",
            "child_source_id": "child-303",
            "child_status": "failed",
            "child_result": {
                "run_id": 1303,
                "failure_stage": "network",
                "failure_event_id": 2303,
                "error": "网络线路申请失败",
            },
            "payload": {"remaining_steps": ["plan_check"]},
        }
        with (
            patch.object(runtime.account_task_store, "append_event") as append_event,
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(runtime.operation_task_store, "complete_task_dependency") as complete,
        ):
            runtime._handle_ready_completion_dependency(dependency)

        append_event.assert_called_once()
        event_kwargs = append_event.call_args.kwargs
        self.assertEqual("failed", event_kwargs["state"])
        self.assertEqual(
            {
                "child_status": "failed",
                "child_task_id": "child-303",
                "child_run_id": 1303,
                "failure_stage": "network",
                "failure_event_id": 2303,
                "failure_message": "网络线路申请失败",
            },
            event_kwargs["detail"],
        )
        self.assertEqual("partial_success", finish_task.call_args.kwargs["status"])
        complete.assert_called_once_with(303, success=True)

    def test_completion_handler_dispatches_setup_child_without_interactive_parent_lease(self):
        class FakeContext:
            run = {
                "data": {"planned_steps": ["password", "codex"]},
                "trigger": "manual_account_completion",
                "log_file": "",
                "resource_family": "completion_coordinator",
            }
            run_id = 711
            task_id = 712
            account_id = 713
            email = "completion@example.test"
            resource_family = "completion_coordinator"
            config_snapshot = {
                "password_driver": "roxy",
                "twofa_driver": "protocol",
                "config_snapshot_revision": 19,
            }

            def __init__(self):
                self.finished = False
                self.last_result = None
                self.released = 0
                self._transition_lock = threading.RLock()
                self._settlement_intent = None
                self._settlement_obligations = {}

            add_settlement_obligation = runtime.task_gateway.OperationHandlerContext.add_settlement_obligation

            def report(self, **_kwargs):
                return {}

            def lease(self, *, resource_family):
                # 存储层会拒绝协调父任务申请不同资源类型的交互租约。
                raise runtime.task_gateway.OperationLeaseUnavailable(
                    f"账号 lease 不可用：account_id={self.account_id} resource_family={resource_family}"
                )

            def release_lease(self):
                self.released += 1
                return True

            def finish(self, result):
                self.finished = True
                self.last_result = result
                return result.as_dict()

        context = FakeContext()
        with (
            patch.object(runtime.db, "get_account", return_value={}),
            patch.object(
                runtime.account_task_store,
                "submit_durable_operation",
                return_value={
                    "accepted": True,
                    "busy": False,
                    "task_id": 714,
                    "run_id": 715,
                    "source_system": "webui_runtime",
                    "source_id": "account-completion-setup:712:711",
                },
            ) as submit,
            patch.object(runtime.operation_task_store, "register_task_dependency") as register,
            patch.object(runtime.codex_retry_service, "run_twofa_worker") as setup_worker,
        ):
            result = runtime._handle_native_account_completion(context)
            # Native handoff records a typed tail; the handler does not write
            # the dependency before the parent's terminal receipt.
            register.assert_not_called()
            self.assertEqual(1, len(context._settlement_obligations))
            obligation = next(iter(context._settlement_obligations.values()))
            self.assertEqual("completion_dependency", obligation["action_kind"])
            self.assertFalse(obligation["blocks_permit"])
            register.return_value = {"status": "waiting"}
            parent = {"id": context.task_id, "last_run_id": context.run_id,
                      "status": "partial_success"}
            # Exercise the real local tail consumer independently using its
            # persisted-parent readback contract. Settlement scheduling is
            # covered by the native fixture integration tests.
            with (
                patch.object(runtime.operation_task_store, "get_task", side_effect=lambda task_id, **_kw:
                             parent if task_id == context.task_id else {"status": "queued"}),
                patch.object(runtime.operation_task_store, "mark_task_dependency_ready", return_value=[]),
            ):
                self.assertTrue(completion_execution.apply_settlement_dependency(obligation["payload"]))

        self.assertTrue(context.finished)
        self.assertEqual("partial_success", result.status)
        setup_worker.assert_not_called()
        submit.assert_called_once()
        self.assertEqual("account_setup_retry", submit.call_args.kwargs["task_type"])
        self.assertEqual("openai_interactive", submit.call_args.kwargs["resource_family"])
        self.assertEqual(["password"], submit.call_args.kwargs["data"]["steps"])
        self.assertEqual(context.config_snapshot, submit.call_args.kwargs["config_snapshot"])
        register.assert_called_once()
        self.assertEqual("webui_runtime", register.call_args.kwargs["child_source_system"])
        self.assertEqual(
            "714",
            register.call_args.kwargs["child_source_id"],
        )
        self.assertEqual(["codex"], register.call_args.kwargs["payload"]["remaining_steps"])
        self.assertGreaterEqual(context.released, 1)

    def test_ready_dependency_submission_uses_shared_budget_without_claiming(self):
        from core.operations.concurrency import ExecutionContext

        dependency = {"id": 901, "status": "running", "payload": {}}
        execution = ExecutionContext("fixture-permit", "fixture-execution", "operation_dependency:901", "account_setup_retry", dependency)
        claimed = {**dependency, "_execution_context": execution}
        with (
            patch.object(runtime._ACCOUNT_EXECUTOR, "try_submit", return_value=object()) as submit,
            patch.object(runtime.operation_task_store, "claim_task_dependency") as claim,
        ):
            result = runtime._submit_ready_completion_dependency(claimed)

        self.assertIsNotNone(result)
        claim.assert_not_called()
        self.assertEqual(1, submit.call_count)
        self.assertIs(runtime.task_gateway.execute_admitted, submit.call_args.args[0])
        self.assertIs(execution, submit.call_args.args[1])
        self.assertTrue(callable(submit.call_args.args[2]))

    def test_busy_ready_dependency_returns_to_durable_queue_without_timer(self):
        from core.operations import concurrency
        from core.storage.operations import dependency_handoffs

        execution = SimpleNamespace(
            execution_key="operation_dependency:902", permit_id="fixture-permit",
            execution_id="fixture-execution", claimed_run={"id": 902, "attempts": 1},
        )
        dependency = {"id": 902, "status": "running", "payload": {},
                      "_execution_context": execution}
        with (
            patch.object(runtime._ACCOUNT_EXECUTOR, "try_submit", return_value=None),
            patch.object(dependency_handoffs, "requeue_dependency", return_value=True) as requeue,
            patch.object(concurrency, "release_execution") as release,
            patch.object(runtime.task_gateway, "notify_dispatch") as notify,
        ):
            self.assertIsNone(runtime._submit_ready_completion_dependency(dependency))

        requeue.assert_called_once_with(
            902, permit_id="fixture-permit", execution_id="fixture-execution",
            attempts=1, reason="executor_submit_failed",
        )
        release.assert_called_once_with(execution, reason="executor_submit_failed")
        notify.assert_called_once_with()
