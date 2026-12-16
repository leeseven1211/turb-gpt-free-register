"""Roxy 刷新 AT 的驱动选择、任务受理和代理线路。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core.accounts.liveness import service
from core.accounts.liveness.roxy import flow as roxy_liveness
from tests.accounts.roxy_refresh_support import EMAIL


class RoxyRefreshRouteCases:
    def test_driver_selection_and_frozen_snapshot_keep_browser_independent_of_protocol_version(self):
        from config import account

        with patch.object(account, "ACCOUNT_AT_REFRESH_DRIVER", "browser_roxy", create=True):
            self.assertEqual("browser_roxy", service._resolve_refresh_driver())
            for alias in ("roxy", "browser_roxy"):
                self.assertEqual("browser_roxy", service._resolve_refresh_driver(alias))
            self.assertIsNone(service._refresh_protocol_version("browser_roxy"))
            self.assertEqual("protocol", service._resolve_refresh_driver(config_snapshot={
                "refresh_driver": "protocol", "refresh_protocol_version": "v1",
            }))
        self.assertEqual("ACCOUNT_AT_REFRESH_DRIVER", service.LIVE_CONFIG_ALLOWLIST["refresh_driver"])
        self.assertEqual("ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED", service.LIVE_CONFIG_ALLOWLIST["refresh_roxy_debug_enabled"])

    def test_enqueue_does_not_replace_browser_driver_for_invalid_email(self):
        from config import account

        with (
            patch.object(account, "ACCOUNT_AT_REFRESH_DRIVER", "browser_roxy", create=True),
            patch.object(service.db, "get_account", return_value={"id": 1, "email_invalid": True, "access_token": "fixture-at"}),
            patch.object(service.db, "account_is_deactivated", return_value=False),
            patch.object(service.db, "claim_account_live_check", return_value=True),
            patch.object(service, "_append_log"),
            patch.object(service, "_submit_native_live", return_value={"accepted": True, "task_id": 2, "run_id": 3}) as submit,
        ):
            result = service.enqueue_account_live_check(
                account_id=1, email=EMAIL, force_refresh=True,
                config_snapshot={"refresh_driver": "browser_roxy", "auth_profile_mode": "current"},
            )

        self.assertTrue(result["accepted"])
        self.assertEqual("browser_roxy", submit.call_args.kwargs["refresh_driver"])
        self.assertEqual("browser_roxy", result["token_refresh_driver"])
        self.assertNotIn("protocol_version", result)

    def test_inline_preserves_browser_driver_for_invalid_email(self):
        context = SimpleNamespace(task_id=2)
        with (
            patch.object(service.db, "get_account", return_value={"id": 1, "email_invalid": True, "access_token": "fixture-at"}),
            patch.object(service.db, "account_is_deactivated", return_value=False),
            patch.object(service.db, "claim_account_live_check", return_value=True),
            patch.object(service, "_run_live_check", return_value={"ok": True}) as run,
        ):
            result = service.run_account_live_check_inline(
                account_id=1, email=EMAIL, trigger="fixture", force_refresh=True,
                operation_context=context,
                config_snapshot={"refresh_driver": "browser_roxy", "refresh_protocol_version": "v1"},
            )

        self.assertTrue(result["accepted"])
        self.assertEqual("browser_roxy", run.call_args.kwargs["refresh_driver"])

    def test_refresh_reports_browser_preparation_before_password_stage(self):
        reporter = MagicMock()
        route = MagicMock(proxy_url="http://proxy.example:8080")
        route.public_dict.return_value = {"network_route": "proxy", "proxy_region": "US"}
        browser_result = {
            "ok": True,
            "status": "live",
            "access_token": "fixture-fresh",
            "session": {},
            "live_check_driver": "browser_roxy",
            "auth_method": "roxy_browser",
        }
        with (
            patch.object(service.db, "mark_account_live_check_running", return_value=True),
            patch.object(service.db, "get_account", return_value={"email_invalid": True, "access_token": "fixture-at"}),
            patch.object(service.db, "update_account_liveness", return_value=True),
            patch.object(service, "_reporter", return_value=reporter),
            patch.object(service, "_append_log"),
            patch.object(service, "_checkpoint"),
            patch.object(service, "token_claims", return_value={}),
            patch.object(service, "_resolve_at_refresh_country", return_value=None),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch("core.accounts.operation_results.own_account_route", side_effect=lambda _context, original_route, **_kwargs: original_route),
            patch.object(roxy_liveness, "refresh_access_token", return_value=browser_result),
        ):
            result = service._run_live_check(
                account_id=1, email=EMAIL, trigger="fixture", proxy=None,
                force_refresh=True, refresh_driver="browser_roxy",
                config_snapshot={"auth_raw_context_enabled": False},
            )

        self.assertTrue(result["ok"])
        running_password = [
            call for call in reporter.stage.call_args_list
            if call.args[:2] == ("login_password", "running")
        ]
        self.assertEqual([], running_password)
        self.assertIn(
            ("browser", "running", "正在启动 Roxy 浏览器"),
            [call.args[:3] for call in reporter.stage.call_args_list],
        )
        self.assertFalse(any(call.kwargs.get("stage") == "login_password" for call in reporter.note.call_args_list))

    def test_direct_browser_worker_acquires_one_route_without_protocol_or_second_fallback(self):
        for success, failure_stage, expected_stage in (
            (True, None, "authenticate"),
            (False, None, "authenticate"),
            (False, "open", "browser"),
            (False, "driver", "browser"),
            (False, "navigation", "page"),
        ):
            with self.subTest(success=success, failure_stage=failure_stage), ExitStack() as stack:
                reporter = MagicMock()
                route = MagicMock(proxy_url="http://proxy.example:8080")
                route.public_dict.return_value = {"network_route": "proxy", "proxy_region": "US"}
                browser_result = ({"ok": True, "status": "live", "access_token": "fixture-fresh", "session": {}}
                                  if success else {"ok": False, "status": "failed", "error": "network_preflight_failed"})
                if failure_stage:
                    browser_result["failure_stage"] = failure_stage
                for item in (
                    patch.object(service.db, "mark_account_live_check_running", return_value=True),
                    patch.object(service.db, "get_account", return_value={"email_invalid": True, "access_token": "fixture-at"}),
                    patch.object(service.db, "update_account_liveness", return_value=True),
                    patch.object(service, "_reporter", return_value=reporter),
                    patch.object(service, "_append_log"),
                    patch.object(service, "token_claims", return_value={}),
                    patch.object(service, "_resolve_at_refresh_country", return_value=None),
                ):
                    stack.enter_context(item)
                acquire = stack.enter_context(patch("core.proxy.account_routes.acquire_account_proxy", return_value=route))
                browser = stack.enter_context(patch.object(roxy_liveness, "refresh_access_token", return_value=browser_result))
                protocol = stack.enter_context(patch("core.accounts.liveness.protocol.refresh.refresh_access_token"))
                legacy = stack.enter_context(patch.object(service, "check_account_liveness"))

                result = service._run_live_check(
                    account_id=1, email=EMAIL, trigger="fixture", proxy=None,
                    force_refresh=True, refresh_driver="browser_roxy",
                    config_snapshot={"auth_raw_context_enabled": False, "roxy_fallback_enabled": True},
                )

                self.assertEqual(success, result["ok"])
                self.assertEqual("browser_roxy", result["token_refresh_driver"])
                self.assertNotIn("protocol_version", result)
                acquire.assert_called_once()
                browser.assert_called_once()
                protocol.assert_not_called()
                legacy.assert_not_called()
                self.assertTrue(any(call.args[:2] == (expected_stage, "success" if success else "failed")
                                    for call in reporter.stage.call_args_list))
                self.assertFalse(any(call.args[:2] == ("email_otp", "success") for call in reporter.stage.call_args_list))
