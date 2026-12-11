"""刷新 AT 任务类型、远端调用与账号写回确认用例。"""
from __future__ import annotations

from unittest.mock import patch
from core import db
from core.accounts.liveness import service as live_check_service
from core.storage.operations import store as operation
from tests.operations.maintenance_gateway_support import _Route


class RefreshDispatchCases:
    def test_native_refresh_unknown_finishes_attention_required_after_business_writeback(self):
        account_id = self._account("native-refresh-unknown@example.test")
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", return_value={
                "ok": False,
                "status": "failed",
                "error": "protocol_v2_unknown_error",
            }),
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=True),
            patch("core.accounts.liveness.roxy.flow.available", side_effect=AssertionError("unknown refresh must not fallback")),
            patch.object(live_check_service, "TaskReporter", side_effect=AssertionError("native reporter")),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id,
                email="native-refresh-unknown@example.test",
                trigger="token_refresh_manual",
                force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        self.assertEqual("failed", result["status"])
        self.assertTrue(result["reconcile_required"])
        self.assertEqual("attention_required", result["database_status"])
        run = operation.get_run(submitted["run_id"])
        self.assertEqual("attention_required", run["status"])
        self.assertEqual("request_unknown", run["result_summary"]["outcome"])
        self.assertTrue(run["result_summary"]["reconcile_required"])
        self.assertEqual("failed", db.get_account(account_id)["live_check_status"])

    def test_native_refresh_route_rejection_does_not_open_remote_boundary(self):
        account_id = self._account("native-refresh-route-rejected@example.test")

        def reject_before_remote_write(_email, **kwargs):
            self.assertTrue(callable(kwargs.get("on_remote_request_started")))
            return {
                "ok": False,
                "status": "failed",
                "error": "auth_route_rejected",
                "error_category": "network",
                "http_status": 403,
                "auth_method": "protocol_v2",
                "roxy_fallback_allowed": True,
            }

        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", side_effect=reject_before_remote_write),
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=False),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id,
                email="native-refresh-route-rejected@example.test",
                trigger="token_refresh_manual",
                force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        self.assertEqual("failed", result["status"])
        self.assertEqual("failed", db.get_account(account_id)["live_check_status"])
        run = operation.get_run(submitted["run_id"])
        self.assertEqual("failed", run["status"])
        self.assertNotIn("remote_intent", run["data"])
        events = operation.list_task_events(
            submitted["task_id"], run_id=submitted["run_id"], limit=100,
        )["items"]
        self.assertFalse(any(event.get("event_type") == "remote.request_started" for event in events))
        self.assertFalse(any(event.get("event_type") == "remote.receipt_unknown" for event in events))

    def test_force_refresh_uses_token_refresh_native_task_type_for_any_trigger(self):
        account_id = self._account("refresh-at-trigger@example.test")
        with (
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch.object(live_check_service, "_captured_proxy_source", return_value="direct"),
            patch.object(live_check_service, "_append_log"),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id,
                email="refresh-at-trigger@example.test",
                trigger="manual_refresh_at",
                force_refresh=True,
            )

        self.assertTrue(submitted["accepted"])
        run = operation.get_run(submitted["run_id"])
        self.assertIsNotNone(run)
        self.assertEqual("token_refresh", run["task_type"])

    def test_native_refresh_confirms_only_after_response_writeback_and_readback(self):
        account_id = self._account("native-refresh-confirmed@example.test")
        refresh_result = {
            "ok": True,
            "status": "live",
            "access_token": "fresh-token",
            "session": {"account": {"planType": "free"}},
            "auth_method": "protocol_v2",
            "password_auth_status": "verified",
            "live_check_driver": "protocol_v2",
            "validation_method": "authenticated_session",
            "roxy_fallback_allowed": False,
        }
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", return_value=refresh_result) as refresh,
            patch.object(live_check_service, "TaskReporter", side_effect=AssertionError("native reporter")),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id,
                email="native-refresh-confirmed@example.test",
                trigger="token_refresh_manual",
                force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        refresh.assert_called_once()
        self.assertEqual("success", result["status"])
        run = operation.get_run(submitted["run_id"])
        self.assertEqual("success", run["status"])
        self.assertEqual("token_refresh", run["data"]["remote_intent"]["action"])
        self.assertEqual("confirmed", run["data"]["remote_intent"]["receipt_state"])
        self.assertEqual("confirmed", run["data"]["remote_receipt"]["outcome"])
        receipt_events = [
            event for event in operation.list_task_events(
                submitted["task_id"], run_id=submitted["run_id"], limit=100,
            )["items"]
            if event.get("event_type") == "remote.receipt_received"
        ]
        self.assertEqual(2, len(receipt_events))
        account = db.get_account(account_id)
        self.assertEqual("fresh-token", account["access_token"])
        self.assertEqual("live", account["live_check_status"])

    def test_native_refresh_exception_after_remote_boundary_is_request_unknown(self):
        account_id = self._account("native-refresh-exception@example.test")
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "_resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()),
            patch(
                "core.accounts.liveness.protocol.v2.refresh_access_token",
                side_effect=RuntimeError("transport disconnected"),
            ),
            patch.object(live_check_service, "_roxy_fallback_enabled", return_value=True),
            patch("core.accounts.liveness.roxy.flow.available", side_effect=AssertionError("must not retry unknown refresh")),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id,
                email="native-refresh-exception@example.test",
                trigger="token_refresh_manual",
                force_refresh=True,
            )
            result = self._run_native("token_refresh", submitted["run_id"])

        self.assertEqual("failed", result["status"])
        self.assertTrue(result["reconcile_required"])
        run = operation.get_run(submitted["run_id"])
        self.assertEqual("attention_required", run["status"])
        self.assertEqual("refresh_driver_exception", run["result_summary"]["cause_code"])
        self.assertEqual("RuntimeError", run["result_summary"]["auth_diagnostics"]["exception_type"])
        self.assertEqual("unknown", run["data"]["remote_intent"]["receipt_state"])
        self.assertEqual("unknown", run["data"]["remote_receipt"]["outcome"])
        self.assertEqual("failed", db.get_account(account_id)["live_check_status"])
