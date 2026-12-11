# -*- coding: utf-8 -*-
import logging
import unittest
from unittest.mock import patch

from flask import Flask

from core.accounts import completion_execution, operation_results
from webui import runtime
from tests.webui.webui_runtime_fixture import WebUIRuntimeFixture


class WebUIRuntimeCompletionDispatchTests(WebUIRuntimeFixture, unittest.TestCase):
    def test_completion_accepts_pending_registration_without_original_job(self):
        context = runtime.WebUIContext(Flask("test-runtime"), logging.getLogger("test-runtime"))
        account = {
            "id": 591,
            "email": "pending@example.test",
            "access_token": "",
            "extra_json": '{"account_password":"Password!123"}',
        }
        account["registration_target_status"] = "email_verification_pending"
        settings = {
            "password_enabled": True, "plan_check_enabled": True,
            "twofa_enabled": True, "codex_enabled": False, "refresh_at_enabled": True,
        }
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(runtime, "_runtime_execution_settings", return_value=(settings, tuple(settings), settings)),
            patch.object(runtime, "_register_runtime_handlers"),
            patch.object(runtime.account_task_store, "submit_durable_operation", return_value={"accepted": True, "task_id": 861}) as submit,
            patch.object(runtime.db, "get_latest_registration_job_for_account", return_value=None),
            patch("core.registration.service.retry_job") as retry_job,
        ):
            result = context.enqueue_account_completion(591)

        self.assertTrue(result["accepted"])
        self.assertEqual(861, result["task_id"])
        self.assertEqual(["refresh_at", "password", "plan_check", "twofa"], submit.call_args.kwargs["data"]["planned_steps"])
        retry_job.assert_not_called()

    def test_completion_blocks_only_when_same_account_registration_is_active(self):
        context = runtime.WebUIContext(Flask("test-runtime"), logging.getLogger("test-runtime"))
        account = {"id": 591, "email": "pending@example.test", "access_token": ""}
        self.registration_guard.return_value = {"id": 836, "status": "running", "job_type": "registration_resume"}
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(runtime.account_task_store, "submit_durable_operation") as submit,
            patch("core.registration.service.retry_job") as retry_job,
        ):
            result = context.enqueue_account_completion(591)
        self.assertFalse(result["accepted"])
        self.assertTrue(result["busy"])
        self.assertEqual("registration_in_progress", result["error_code"])
        submit.assert_not_called()
        retry_job.assert_not_called()

    def test_queued_completion_rechecks_registration_before_dispatch(self):
        from types import SimpleNamespace

        context = SimpleNamespace(account_id=591, email="pending@example.test", run={})
        self.registration_guard.return_value = {"id": 836, "status": "running"}
        with patch.object(completion_execution, "run_account_completion_worker") as worker:
            with self.assertRaises(runtime.task_gateway.OperationLeaseUnavailable):
                runtime._handle_native_account_completion(context)
        worker.assert_not_called()

    def test_completion_setup_child_rechecks_registration_before_remote_work(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from unittest.mock import Mock

        context = SimpleNamespace(
            account_id=591, email="pending@example.test", task_id=999, run_id=1000,
            task_type="account_setup_retry",
            config_snapshot={}, run={"data": {"completion_auth": True, "steps": ["twofa"]}},
            lease=lambda **_kwargs: nullcontext(), report=Mock(),
            remote_request_started=Mock(), remote_request_receipt=Mock(),
        )
        self.registration_guard.return_value = {"id": 836, "status": "running"}
        with (
            patch.object(runtime.codex_retry_service, "run_twofa_worker", return_value={"ok": True, "status": "success"}) as worker,
            patch.object(operation_results, "account_setup_receipt", return_value=("confirmed", {})),
            patch.object(operation_results, "finish_native_context"),
        ):
            with self.assertRaises(runtime.task_gateway.OperationLeaseUnavailable):
                runtime._handle_native_account_setup(context)
        worker.assert_not_called()
        context.remote_request_started.assert_not_called()

    def test_pending_history_does_not_cancel_refresh_child(self):
        account = {
            "id": 591, "email": "pending@example.test", "access_token": "",
            "extra_json": '{"registration_checkpoint":"email_verification_pending","account_password":"Password!123"}',
        }
        settings = {"refresh_at_enabled": True, "password_enabled": False,
                    "plan_check_enabled": False, "twofa_enabled": False, "codex_enabled": False}
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish,
            patch.object(runtime.db, "get_account", return_value=account),
            patch("config.account.completion_settings", return_value=settings),
            patch.object(runtime.live_check_service, "enqueue_account_live_check", return_value={"accepted": True, "task_id": 1001}) as enqueue,
            patch.object(runtime.operation_task_store, "register_task_dependency"),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                account["email"], account_id=591, task_id=999,
                task_trigger="manual_account_completion", planned_steps=["refresh_at"], settings=settings,
            )
        enqueue.assert_called_once()
        self.assertTrue(enqueue.call_args.kwargs["allow_missing_token"])
        self.assertEqual("partial_success", finish.call_args.kwargs["status"])

    def test_queued_refresh_respects_frozen_switch_when_current_config_is_off(self):
        account = {
            "id": 591,
            "email": "pending@example.test",
            "access_token": "",
            "extra_json": '{"registration_checkpoint":"email_verification_pending","account_password":"Password!123"}',
        }
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(runtime.db, "get_account", return_value=account),
            patch("config.account.completion_settings", return_value={
                "password_enabled": True,
                "plan_check_enabled": True,
                "twofa_enabled": True,
                "codex_enabled": False,
                "refresh_at_enabled": False,
            }),
            patch.object(runtime.live_check_service, "enqueue_account_live_check", return_value={"accepted": True, "task_id": 1001}) as enqueue_live,
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "pending@example.test",
                account_id=591,
                task_id=999,
                task_trigger="manual_account_completion",
                planned_steps=["refresh_at"],
                settings={"refresh_at_enabled": True},
            )

        enqueue_live.assert_called_once()
        self.assertEqual("partial_success", finish_task.call_args.kwargs["status"])

    def test_refresh_busy_without_child_returns_completion_to_queue(self):
        account = {"id": 591, "email": "pending@example.test", "access_token": ""}
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish,
            patch.object(runtime.operation_task_store, "register_task_dependency") as dependency,
            patch.object(runtime.db, "get_account", return_value=account),
            patch("config.account.completion_settings", return_value={"refresh_at_enabled": True}),
            patch.object(runtime.live_check_service, "enqueue_account_live_check", return_value={
                "accepted": False, "busy": True, "error_code": "registration_in_progress",
                "error": "该账号仍有注册任务正在执行",
            }),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            with self.assertRaises(runtime.task_gateway.OperationLeaseUnavailable):
                runtime._run_account_completion_worker(
                    account["email"], account_id=591, task_id=999,
                    task_trigger="manual_account_completion", planned_steps=["refresh_at"],
                    settings={"refresh_at_enabled": True},
                )
        finish.assert_not_called()
        dependency.assert_not_called()

    def test_refresh_submission_is_partial_until_child_finishes(self):
        account = {
            "id": 592,
            "email": "registered@example.test",
            "access_token": "",
            "extra_json": "{}",
        }
        queued = {"accepted": True, "busy": False, "task_id": 1001}
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(runtime.db, "get_account", return_value=account),
            patch("config.account.completion_settings", return_value={
                "password_enabled": False,
                "plan_check_enabled": False,
                "twofa_enabled": False,
                "codex_enabled": False,
                "refresh_at_enabled": True,
            }),
            patch.object(runtime.live_check_service, "enqueue_account_live_check", return_value=queued),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "registered@example.test",
                account_id=592,
                task_id=1000,
                task_trigger="manual_account_completion",
                planned_steps=["refresh_at"],
                settings={"refresh_at_enabled": True},
            )

        self.assertEqual("partial_success", finish_task.call_args.kwargs["status"])
