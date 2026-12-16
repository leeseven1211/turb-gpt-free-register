# -*- coding: utf-8 -*-
"""统一协议只进入显式 AT 刷新，并随新任务冻结。"""
import unittest
from contextlib import ExitStack
from unittest.mock import MagicMock, patch

from config import account as account_config
from core.accounts.liveness import service


class ProtocolV3SelectionTests(unittest.TestCase):
    def test_version_field_is_retired_and_new_aliases_use_protocol(self):
        from config import schema
        self.assertNotIn("OPENAI_PROTOCOL_VERSION", schema.CONFIG_SCHEMA)
        for alias in ("v1", "v2", "v3", "protocol_v2", "protocol_v3"):
            with self.subTest(alias=alias):
                self.assertEqual("protocol", service._resolve_refresh_driver(alias))
        self.assertEqual("protocol", service._refresh_driver_request("protocol_v3"))

    def test_new_request_keeps_roxy_independent_of_old_global_version(self):
        self.assertEqual("protocol", service._resolve_refresh_driver(
            config_snapshot={"refresh_driver": "protocol", "refresh_protocol_version": "v3"},
        ))
        self.assertEqual("browser_roxy", service._resolve_refresh_driver(
            config_snapshot={"refresh_driver": "browser_roxy", "refresh_protocol_version": "v3"},
        ))

    def test_invalid_email_does_not_downgrade_v3_task_to_v2(self):
        account = {"id": 7, "email": "fixture@example.test", "access_token": "fixture-at", "email_invalid": True}
        with (
            patch.object(service.db, "get_account", return_value=account),
            patch.object(service.db, "account_is_deactivated", return_value=False),
            patch.object(service.db, "claim_account_live_check", return_value=True),
            patch.object(service, "_append_log"),
            patch.object(service.account_task_store, "submit_durable_operation", return_value={
                "accepted": True, "task_id": 101, "run_id": 1001, "status": "queued",
            }) as submit,
        ):
            result = service.enqueue_account_live_check(
                account_id=7, email=account["email"], trigger="token_refresh_manual", force_refresh=True,
                driver="v3",
            )
        self.assertTrue(result["accepted"])
        self.assertEqual("protocol", result["token_refresh_driver"])
        self.assertEqual("protocol", submit.call_args.kwargs["data"]["refresh_driver"])

    def test_worker_routes_v3_with_account_and_keeps_old_drivers_idle(self):
        for proxy in (None, "http://proxy.example:8080"):
            with self.subTest(proxy=proxy), ExitStack() as stack:
                reporter = MagicMock()
                route = MagicMock(proxy_url="http://proxy.example:8080")
                route.public_dict.return_value = {"network_route": "proxy"}
                for item in (
                    patch.object(service.db, "mark_account_live_check_running", return_value=True),
                    patch.object(service.db, "get_account", return_value={"id": 7, "email_invalid": True, "access_token": "fixture-old"}),
                    patch.object(service.db, "update_account_liveness", return_value=True),
                    patch.object(service, "_reporter", return_value=reporter),
                    patch.object(service, "_append_log"),
                    patch.object(service, "token_claims", return_value={}),
                    patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
                ):
                    stack.enter_context(item)
                v3 = stack.enter_context(patch("core.accounts.liveness.protocol.refresh.refresh_access_token", return_value={
                    "ok": True, "status": "live", "access_token": "fixture-fresh", "session": {},
                    "session_reused": True, "auth_method": "session_cookie", "live_check_driver": "protocol",
                }))
                v2 = stack.enter_context(patch("core.accounts.liveness.protocol.v2.refresh_access_token"))
                legacy = stack.enter_context(patch.object(service, "check_account_liveness"))
                browser = stack.enter_context(patch("core.accounts.liveness.roxy.flow.refresh_access_token"))
                result = service._run_live_check(
                    account_id=7, email="fixture@example.test", trigger="fixture", proxy=proxy,
                    force_refresh=True, refresh_driver="v3",
                    config_snapshot={
                        "auth_raw_context_enabled": False,
                        "roxy_fallback_enabled": False,
                        "refresh_at_country": "US",
                    },
                )
                self.assertTrue(result["ok"])
                self.assertNotIn("protocol_version", result)
                self.assertEqual(7, v3.call_args.kwargs["account_id"])
                v3.assert_called_once()
                v2.assert_not_called()
                legacy.assert_not_called()
                browser.assert_not_called()
                self.assertTrue(any(call.args[:2] == ("login_password", "skipped") for call in reporter.stage.call_args_list))
                self.assertFalse(any(call.args[:2] == ("email_otp", "success") for call in reporter.stage.call_args_list))

    def test_completed_auth_steps_remain_success_when_later_stage_fails(self):
        for cause, email_status, mfa_status in (
            ("mfa_verify_failed", "success", "failed"),
            ("workspace_select_failed", "success", "success"),
            ("session_fetch_failed", "success", "success"),
        ):
            with self.subTest(cause=cause):
                reporter = MagicMock()
                service._report_protocol_v2_refresh(reporter, {
                    "ok": False, "live_check_driver": "protocol", "error_code": cause,
                    "auth_method": "password_email_otp_mfa", "password_auth_status": "verified",
                    "email_otp_status": email_status, "mfa_status": mfa_status,
                })
                stages = {call.args[0]: call.args[1] for call in reporter.stage.call_args_list}
                self.assertEqual("success", stages["login_password"])
                self.assertEqual(email_status, stages["email_otp"])
                self.assertEqual(mfa_status, stages["mfa_challenge"])
                self.assertNotIn("token", stages)


if __name__ == "__main__":
    unittest.main()
