# -*- coding: utf-8 -*-
import unittest
from unittest.mock import patch


from core.accounts import operation_results
from webui import runtime
from tests.webui.webui_runtime_fixture import WebUIRuntimeFixture


class WebUIRuntimeDiagnosticsTests(WebUIRuntimeFixture, unittest.TestCase):
    def test_native_lifecycle_preserves_specific_error_with_pending_receipt(self):
        class Context:
            def finish(self, result):
                return result.as_dict()

        for status, summary in (
            ("attention_required", {}),
            ("failed", {"outcome": "request_unknown"}),
        ):
            with self.subTest(status=status):
                result = runtime._NativeTaskLifecycle(Context()).finish_task(
                    1, status=status, message="密码认证未完成",
                    error="password_sentinel_failed", result_summary=summary,
                )
                self.assertEqual("password_sentinel_failed", result["error"])
                self.assertTrue(result["result_summary"]["reconcile_required"])

    def test_safe_operation_result_preserves_specific_cause_without_private_payload(self):
        result = runtime._safe_operation_result({
            "status": "attention_required", "message": "密码认证未完成",
            "error": "password_sentinel_failed", "cause_code": "password_sentinel_failed",
            "auth_diagnostics": {"operation": "password_sentinel", "curl_error_code": 35, "cookie": "private"},
            "password": "private",
        })
        self.assertEqual("password_sentinel_failed", result.error)
        self.assertEqual("password_sentinel_failed", result.summary["cause_code"])
        self.assertEqual(35, result.summary["auth_diagnostics"]["curl_error_code"])
        self.assertNotIn("cookie", result.summary["auth_diagnostics"])
        self.assertNotIn("password", result.summary)

    def test_safe_operation_result_projects_failed_nested_password_reset_diagnostics(self):
        result = runtime._safe_operation_result({
            "status": "failed",
            "message": "重置密码发码请求未完成",
            "error": "password_reset_stage_failed",
            "password_setup": {
                "status": "failed",
                "error": "password_reset_stage_failed",
                "cause_code": "password_reset_request_failed",
                "stage": "email_otp",
                "mutation_submitted": False,
                "action_dispatched": False,
                "remote_receipt_state": "not_submitted",
                "cause_diagnostics": {
                    "operation": "email_otp_send",
                    "response_observed": False,
                    "method": "POST",
                    "endpoint": "password_reset_send_otp",
                    "native_wreq_error": True,
                    "private_artifact_written": True,
                    "exception_text": "private text must not pass",
                },
            },
        })

        self.assertEqual("password_reset_request_failed", result.summary["cause_code"])
        self.assertEqual("email_otp_send", result.summary["cause_diagnostics"]["operation"])
        self.assertFalse(result.summary["cause_diagnostics"]["response_observed"])
        self.assertNotIn("exception_text", result.summary["cause_diagnostics"])
        self.assertNotIn("exception_text", str(result.summary))

    def test_safe_operation_result_keeps_generic_cause_diagnostics(self):
        result = runtime._safe_operation_result({
            "status": "failed",
            "message": "密码前置校验失败",
            "error": "password_sentinel_failed",
            "cause_code": "password_sentinel_failed",
            "cause_diagnostics": {
                "operation": "password_sentinel",
                "failure_kind": "http_error",
                "http_status": 403,
                "curl_error_code": 35,
            },
        })

        self.assertEqual("password_sentinel", result.summary["cause_diagnostics"]["operation"])
        self.assertEqual(403, result.summary["cause_diagnostics"]["http_status"])
        self.assertEqual(35, result.summary["cause_diagnostics"]["curl_error_code"])

    def test_native_account_setup_records_remote_intent_and_requires_local_proof(self):
        class FakeContext:
            task_type = "account_setup_retry"
            run = {
                "data": {
                    "steps": ["password"],
                    "task_trigger": "test-account-setup",
                },
                "trigger": "test-account-setup",
                "log_file": "",
            }
            run_id = 71
            task_id = 81
            account_id = 91
            execution_fence = {"run_id": 71, "execution_id": "fixture-execution", "lease_token": "fixture-lease"}
            email = "setup@example.test"
            config_snapshot = {
                "password_driver": "roxy",
                "plan_check_driver": "protocol",
                "twofa_driver": "protocol",
            }

            def __init__(self):
                self.finished = False
                self.last_result = None
                self.receipts = []

            def report(self, **_kwargs):
                return {}

            def lease(self, **_kwargs):
                class LeaseContext:
                    def __enter__(self_inner):
                        return self_inner

                    def __exit__(self_inner, _exc_type, _exc, _tb):
                        return False

                return LeaseContext()

            def remote_request_started(self, *args, **kwargs):
                self.started = (args, kwargs)
                return {}

            def remote_request_receipt(self, **kwargs):
                self.receipts.append(kwargs)
                return {}

            def finish(self, result):
                self.finished = True
                self.last_result = result
                return result.as_dict()

        context = FakeContext()
        with (
            patch.object(
                runtime.codex_retry_service,
                "run_twofa_worker",
                return_value={"status": "success", "ok": True, "message": "submitted"},
            ) as worker,
            patch.object(
                operation_results,
                "account_setup_receipt",
                return_value=(
                    "local_commit_required",
                    {
                        "remote_response_received": True,
                        "remote_result_confirmed": True,
                        "local_business_writeback_confirmed": False,
                        "local_readback_confirmed": False,
                        "local_readback_checks": {"password": False},
                    },
                ),
            ),
        ):
            result = runtime._handle_native_account_setup(context)

        self.assertTrue(context.finished)
        self.assertIsNotNone(result)
        self.assertEqual("request_unknown", result.status)
        self.assertEqual("account_setup_local_commit_failed", result.error)
        self.assertEqual("account_setup_local_commit_failed", result.summary["cause_code"])
        self.assertEqual("account_setup", context.started[0][0])
        self.assertEqual("remote_write", context.started[1]["intent_kind"])
        self.assertEqual("local_commit_required", context.receipts[0]["outcome"])
        self.assertEqual(0, worker.call_args.kwargs["task_id"])
        self.assertFalse(worker.call_args.kwargs["manage_task"])

        failed_context = FakeContext()
        with (
            patch.object(runtime.codex_retry_service, "run_twofa_worker", return_value={
                "status": "failed", "message": "密码认证未完成", "error": "password_sentinel_failed",
                "cause_code": "password_sentinel_failed",
                "auth_diagnostics": {"operation": "password_sentinel", "curl_error_code": 35},
            }),
            patch.object(operation_results, "account_setup_receipt", return_value=("unknown", {})),
        ):
            failed_result = runtime._handle_native_account_setup(failed_context)
        self.assertEqual("password_sentinel_failed", failed_result.error)
        self.assertEqual("password_sentinel_failed", failed_result.summary["cause_code"])
        self.assertEqual(35, failed_result.summary["auth_diagnostics"]["curl_error_code"])
        self.assertTrue(failed_result.summary["reconcile_required"])
