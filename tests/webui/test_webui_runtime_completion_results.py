# -*- coding: utf-8 -*-
import logging
import unittest
from unittest.mock import patch

from flask import Flask

from webui import runtime
from tests.webui.webui_runtime_fixture import WebUIRuntimeFixture


class WebUIRuntimeCompletionResultTests(WebUIRuntimeFixture, unittest.TestCase):
    def test_registration_resume_continues_when_remote_state_is_unknown(self):
        class FakeContext:
            run = {
                "data": {
                    "source_job_id": 836,
                    "remote_account_state": "request_unknown",
                },
                "trigger": "manual_account_completion",
                "log_file": "",
            }

            def __init__(self):
                self.finished = False
                self.last_result = None

            def report(self, **_kwargs):
                return {}

            def finish(self, result):
                self.finished = True
                self.last_result = result
                return result.as_dict()

        context = FakeContext()
        with patch(
            "core.registration.service.retry_job",
            return_value={
                "ok": True,
                "created": True,
                "message": "已继续原注册任务",
                "job": {"id": 861},
            },
        ) as retry_job:
            result = runtime._handle_native_registration_resume(context)

        self.assertTrue(context.finished)
        self.assertEqual("partial_success", result.status)
        self.assertTrue(result.summary["child_result_authoritative"])
        retry_job.assert_called_once_with(836)

    def test_registration_resume_retry_allows_unknown_attempt(self):
        task = {
            "id": 901,
            "task_type": "registration_resume",
            "source_system": "webui_runtime",
            "status": "attention_required",
            "result_summary": {"outcome": "request_unknown", "reconcile_required": True},
            "next_actions": [{"action": "reconcile"}],
        }
        with (
            patch.object(runtime.task_gateway, "operation_requires_reconciliation", return_value=True),
            patch.object(runtime.operation_task_store, "retry_runtime_task", return_value={"id": 902}) as retry,
            patch.object(runtime.task_gateway, "notify_dispatch") as notify,
        ):
            result = runtime._retry_native_runtime_task(task)

        self.assertTrue(result["accepted"])
        self.assertEqual(902, result["run_id"])
        retry.assert_called_once_with(
            901,
            trigger="manual_retry",
            data={"retry_action": "manual_retry"},
        )
        notify.assert_called_once()

    def test_account_completion_retry_allows_unknown_attempt(self):
        task = {
            "id": 903,
            "task_type": "account_completion",
            "source_system": "webui_runtime",
            "status": "attention_required",
            "result_summary": {"outcome": "request_unknown", "reconcile_required": True},
            "next_actions": [{"action": "reconcile"}],
        }
        with (
            patch.object(runtime.task_gateway, "operation_requires_reconciliation", return_value=True),
            patch.object(runtime.operation_task_store, "retry_runtime_task", return_value={"id": 904}) as retry,
            patch.object(runtime.task_gateway, "notify_dispatch") as notify,
        ):
            result = runtime._retry_native_runtime_task(task)

        self.assertTrue(result["accepted"])
        self.assertEqual(904, result["run_id"])
        retry.assert_called_once_with(
            903,
            trigger="manual_retry",
            data={"retry_action": "manual_retry"},
        )
        notify.assert_called_once()

    def test_stale_password_capability_does_not_block_completion(self):
        context = runtime.WebUIContext(Flask("test-runtime"), logging.getLogger("test-runtime"))
        account = {
            "id": 593,
            "email": "mixed@example.test",
            "access_token": "at",
            "plan_check_status": "success",
            "totp_secret": "",
            "extra_json": '{"account_password_capability":{"eligible":false}}',
            "codex_status": "success",
        }
        settings = {
            "password_enabled": True,
            "plan_check_enabled": True,
            "twofa_enabled": True,
            "codex_enabled": False,
            "refresh_at_enabled": False,
        }
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch("core.storage.registration.get_latest_attempt_by_account", return_value=None),
            patch("config.account.completion_settings", return_value=settings),
            patch.object(
                runtime.account_task_store,
                "submit_durable_operation",
                return_value={
                    "accepted": True,
                    "busy": False,
                    "reused": False,
                    "task_id": 1004,
                    "run_id": 1005,
                    "status": "queued",
                },
            ) as submit,
        ):
            result = context.enqueue_account_completion(593)

        self.assertTrue(result["accepted"])
        self.assertFalse(result["plan"]["blocked"])
        self.assertEqual(["password", "twofa"], result["plan"]["missing_steps"])
        submit.assert_called_once()
        self.assertEqual("account_completion", submit.call_args.kwargs["task_type"])
        self.assertEqual(
            ["password", "twofa"],
            submit.call_args.kwargs["data"]["planned_steps"],
        )

    def test_plan_check_failure_keeps_completed_account_steps_as_partial(self):
        # 终态按持久账号字段读回，模拟 2FA 已写入而套餐查询仍失败。
        account = {
            "id": 593, "email": "mixed@example.test", "access_token": "test-access-token",
            "totp_secret": "test-confirmed-totp", "plan_check_status": "failed",
        }
        settings = {
            "password_enabled": False, "plan_check_enabled": True, "twofa_enabled": True,
            "codex_enabled": False, "refresh_at_enabled": False,
        }
        plan_result = {"status": "failed", "ok": False, "message": "AT 已过期"}
        twofa_result = {"status": "success", "ok": True, "message": "Authenticator 2FA 已启用"}
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(
                runtime.codex_retry_service,
                "run_twofa_worker",
                return_value={
                    "status": "partial_success",
                    "ok": False,
                    "message": "AT 已过期",
                    "plan_check": plan_result,
                    "twofa_setup": twofa_result,
                    "step_results": {"plan_check": plan_result, "twofa": twofa_result},
                },
            ),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "mixed@example.test",
                account_id=593,
                task_id=1005,
                task_trigger="manual_account_completion",
                planned_steps=["plan_check", "twofa"],
                settings=settings,
            )

        self.assertEqual("partial_success", finish_task.call_args.kwargs["status"])
        self.assertEqual(["plan_check"], finish_task.call_args.kwargs["result_summary"]["pending_steps"])
        self.assertEqual(["twofa"], finish_task.call_args.kwargs["result_summary"]["completed_steps"])

    def test_unsupported_account_setup_finishes_parent_as_unsupported(self):
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(
                runtime.codex_retry_service,
                "run_twofa_worker",
                return_value={
                    "status": "unsupported",
                    "ok": False,
                    "message": "密码资格接口 eligible=false",
                },
            ),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "unsupported@example.test",
                account_id=591,
                task_id=1002,
                task_trigger="manual_account_completion",
                planned_steps=["password"],
                settings={},
            )

        self.assertEqual("unsupported", finish_task.call_args.kwargs["status"])
        self.assertIn("eligible=false", finish_task.call_args.kwargs["error"])

    def test_deactivated_account_setup_finishes_parent_as_deactivated(self):
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(
                runtime.codex_retry_service,
                "run_twofa_worker",
                return_value={
                    "status": "deactivated",
                    "ok": False,
                    "message": "账号已废（account_deactivated）",
                    "account_status_persisted": True,
                },
            ),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "deactivated@example.test",
                account_id=591,
                task_id=1003,
                task_trigger="manual_account_completion",
                planned_steps=["password"],
                settings={},
            )

        self.assertEqual("deactivated", finish_task.call_args.kwargs["status"])
        self.assertIn("账号已废", finish_task.call_args.kwargs["message"])
