"""刷新 AT 回执的请求边界、拒绝证据及回退用例。"""
from __future__ import annotations

from unittest.mock import patch
from core import db
from core.accounts.liveness import service as live_check_service
from core.storage.operations import store as operation
from tests.operations.maintenance_gateway_support import _Route


class RefreshReceiptCases:
    def test_sentinel_failure_closes_protocol_receipt_then_browser_uses_new_intent(self):
        account_id = self._account("sentinel-browser@example.test")

        def sentinel_failure(_email, **kwargs):
            kwargs["on_remote_request_started"]()
            return {
                "ok": False, "status": "failed", "error": "password_sentinel_failed",
                "mutation_submitted": False, "action_dispatched": False,
                "remote_request_started": True, "roxy_fallback_allowed": True,
                "auth_diagnostics": {"operation": "password_sentinel", "curl_error_code": 35},
            }

        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", side_effect=sentinel_failure),
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=True),
            patch("core.accounts.liveness.roxy.flow.available", return_value=True),
            patch("core.accounts.liveness.roxy.flow.refresh_access_token", return_value={
                "ok": True, "status": "live", "access_token": "synthetic-refreshed-token",
            }) as browser,
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id, email="sentinel-browser@example.test",
                trigger="token_refresh_manual", force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        self.assertTrue(result["ok"])
        browser.assert_called_once()
        run = operation.get_run(submitted["run_id"])
        self.assertEqual("success", run["status"])
        self.assertEqual("confirmed", run["data"]["remote_receipt"]["outcome"])
        events = operation.list_task_events(submitted["task_id"], run_id=submitted["run_id"], limit=100)["items"]
        starts = [event for event in events if event.get("event_type") == "remote.request_started"]
        self.assertEqual(2, len(starts))
        self.assertTrue(any(
            event.get("event_type") == "remote.receipt_received"
            and event.get("detail", {}).get("outcome") == "not_submitted" for event in events
        ))

    def test_refresh_unknown_is_terminal_reconcile_state_and_does_not_fallback_or_retry(self):
        account_id = self._account("refresh-unknown@example.test")
        route = _Route()
        self.assertTrue(db.claim_account_live_check(account_id, trigger="token_refresh_manual"))
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", return_value={
                "ok": False,
                "status": "failed",
                "error": "protocol_v2_unknown_error",
            }) as refresh,
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=True),
            patch("core.accounts.liveness.roxy.flow.available", side_effect=AssertionError("unknown refresh must not fallback")),
        ):
            result = live_check_service._run_live_check(
                account_id=account_id,
                email="refresh-unknown@example.test",
                proxy=None,
                trigger="token_refresh_manual",
                force_refresh=True,
                refresh_driver="v2",
                release_queue_slot=False,
            )

        refresh.assert_called_once()
        self.assertEqual("failed", result["status"])
        self.assertTrue(result["reconcile_required"])
        self.assertTrue(result["manual_reconcile"])
        self.assertEqual("failed", db.get_account(account_id)["live_check_status"])

    def test_sentinel_failure_without_browser_keeps_specific_failed_result(self):
        account_id = self._account("sentinel-no-browser@example.test")

        def fail_before_password(_email, **kwargs):
            kwargs["on_remote_request_started"]()
            return {
                "ok": False, "status": "failed", "error": "password_sentinel_failed",
                "mutation_submitted": False, "action_dispatched": False,
                "remote_request_started": True, "roxy_fallback_allowed": True,
                "auth_diagnostics": {
                    "operation": "password_sentinel", "curl_error_code": 56,
                    "exception_type": "ConnectionError", "private_value": "synthetic-secret",
                },
            }

        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", side_effect=fail_before_password),
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=False),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id, email="sentinel-no-browser@example.test",
                trigger="token_refresh_manual", force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        self.assertEqual("failed", result["status"])
        self.assertFalse(result.get("reconcile_required"))
        run = operation.get_run(submitted["run_id"])
        self.assertEqual("failed", run["status"])
        self.assertEqual("not_submitted", run["data"]["remote_receipt"]["outcome"])
        self.assertEqual("password_sentinel_failed", run["result_summary"]["cause_code"])
        self.assertEqual("password_sentinel", run["result_summary"]["auth_diagnostics"]["operation"])
        self.assertEqual(56, run["result_summary"]["auth_diagnostics"]["curl_error_code"])
        self.assertNotIn("synthetic-secret", str(run["result_summary"]))

    def test_password_connection_loss_keeps_concrete_cause_and_prevents_browser_retry(self):
        account_id = self._account("password-disconnected@example.test")

        def lost_password_receipt(_email, **kwargs):
            kwargs["on_remote_request_started"]()
            return {
                "ok": False, "status": "failed", "error": "password_result_unknown",
                "mutation_submitted": True, "action_dispatched": True,
                "remote_response_received": False, "reconcile_required": True,
                "auth_diagnostics": {"operation": "password_verify", "curl_error_code": 56},
            }

        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", side_effect=lost_password_receipt),
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=True),
            patch("core.accounts.liveness.roxy.flow.available", side_effect=AssertionError("已派发密码时禁止自动重提")),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id, email="password-disconnected@example.test",
                trigger="token_refresh_manual", force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        self.assertEqual("failed", result["status"])
        self.assertTrue(result["reconcile_required"])
        run = operation.get_run(submitted["run_id"])
        self.assertEqual("attention_required", run["status"])
        self.assertEqual("password_result_unknown", run["result_summary"]["cause_code"])
        self.assertEqual("unknown", run["data"]["remote_receipt"]["outcome"])

    def test_refresh_cause_is_preserved_without_changing_unknown_fence(self):
        account_id = self._account("refresh-cause@example.test")
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", return_value={
                "ok": False,
                "status": "failed",
                "error": "email_otp_failed",
                "error_category": "email",
                "auth_method": "email_otp",
                "remote_request_started": True,
                "roxy_fallback_allowed": False,
                "auth_diagnostics": {
                    "operation": "email_otp",
                    "failure_kind": "no_mail",
                    "exception_type": "ForwardIMAPNoMailTimeout",
                    "private_value": "private-token",
                },
            }),
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=True),
            patch("core.accounts.liveness.roxy.flow.available", side_effect=AssertionError("unknown refresh must not fallback")),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id,
                email="refresh-cause@example.test",
                trigger="token_refresh_manual",
                force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        run = operation.get_run(submitted["run_id"])
        self.assertEqual("failed", result["status"])
        self.assertTrue(result["reconcile_required"])
        self.assertEqual("attention_required", run["status"])
        self.assertEqual("request_unknown", run["result_summary"]["outcome"])
        self.assertTrue(run["result_summary"]["reconcile_required"])
        self.assertEqual("email_otp_failed", run["result_summary"]["cause_code"])
        self.assertEqual("no_mail", run["result_summary"]["auth_diagnostics"]["failure_kind"])
        self.assertNotIn("private-token", str(run["result_summary"]))

    def test_refresh_boundary_and_rejection_require_exact_evidence(self):
        self.assertEqual("email_otp_failed", live_check_service._safe_refresh_cause_code({
            "error_code": "request_unknown",
            "error": "email_otp_failed",
        }))
        self.assertFalse(live_check_service._refresh_result_before_remote_boundary({
            "remote_request_started": True,
            "error": "auth_route_rejected",
        }))
        self.assertTrue(live_check_service._refresh_result_before_remote_boundary({
            "remote_request_started": False,
            "error": "auth_route_rejected",
        }))
        self.assertFalse(live_check_service._refresh_result_is_rejected({
            "error": "password_rejected_email_fallback_failed",
        }))
        self.assertTrue(live_check_service._refresh_result_is_rejected({
            "error": "password_rejected",
        }))
        self.assertTrue(live_check_service._refresh_result_is_rejected({
            "status": "deactivated",
            "error": "password_rejected_email_fallback_failed",
            "password_auth_status": "rejected",
        }))

    def test_password_rejected_email_fallback_failure_keeps_unknown_receipt(self):
        account_id = self._account("refresh-password-fallback@example.test")
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", return_value={
                "ok": False,
                "status": "failed",
                "error": "password_rejected_email_fallback_failed",
                "error_category": "email",
                "password_auth_status": "rejected",
                "auth_method": "protocol_v2",
                "remote_request_started": True,
                "roxy_fallback_allowed": False,
                "auth": {
                    "status": "password_rejected_email_fallback_failed",
                    "code": "password_rejected_email_fallback_failed",
                    "next_action": "stop",
                },
                "auth_diagnostics": {
                    "operation": "password_email_fallback",
                    "failure_kind": "fallback_failed",
                    "cause_code": "email_otp_failed",
                    "cause_failure_kind": "no_mail",
                },
            }),
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=True),
            patch("core.accounts.liveness.roxy.flow.available", side_effect=AssertionError("unknown refresh must not fallback")),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id,
                email="refresh-password-fallback@example.test",
                trigger="token_refresh_manual",
                force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        run = operation.get_run(submitted["run_id"])
        self.assertEqual("failed", result["status"])
        self.assertTrue(result["reconcile_required"])
        self.assertEqual("attention_required", run["status"])
        self.assertEqual("unknown", run["data"]["remote_receipt"]["outcome"])
        self.assertEqual("password_rejected_email_fallback_failed", run["result_summary"]["cause_code"])
        self.assertEqual("email_otp_failed", run["result_summary"]["auth_diagnostics"]["cause_code"])
