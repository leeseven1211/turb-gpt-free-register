"""统一协议和 Rust 内联刷新可显式关闭会话复用。"""
from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from core.accounts.liveness import service


class RefreshSessionReuseOptionTests(unittest.TestCase):
    def inline(self, *, driver, **options):
        with (
            patch.object(service, "deployment_unavailable", return_value=None),
            patch.object(service.db, "get_account", return_value={"id": 7, "access_token": "fixture-at"}),
            patch.object(service.db, "account_is_deactivated", return_value=False),
            patch.object(service.db, "claim_account_live_check", return_value=True),
            patch.object(service, "_run_live_check", return_value={"ok": True}) as worker,
        ):
            result = service.run_account_live_check_inline(
                account_id=7, email="reuse@example.test", trigger="fixture", force_refresh=True,
                driver=driver, operation_context=SimpleNamespace(task_id=17), **options,
            )
        self.assertTrue(result["result"]["ok"])
        return worker.call_args.kwargs

    def worker(self, *, driver, proxy, **options):
        route = MagicMock(proxy_url="http://fixture.example:8080")
        route.public_dict.return_value = {"network_route": "proxy"}
        with ExitStack() as stack:
            for item in (
                patch.object(service.db, "mark_account_live_check_running", return_value=True),
                patch.object(service.db, "get_account", return_value={"id": 7, "access_token": "fixture-at"}),
                patch.object(service.db, "update_account_liveness", return_value=True),
                patch.object(service, "_reporter", return_value=MagicMock()),
                patch.object(service, "_append_log"),
                patch.object(service, "token_claims", return_value={}),
                patch.object(service, "_resolve_protocol_identity", return_value=None),
                patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            ):
                stack.enter_context(item)
            runner = MagicMock(return_value={"ok": True, "status": "live", "access_token": "fixture-fresh", "session": {}})
            stack.enter_context(patch.object(service, "_refresh_execution_runner", return_value=runner))
            result = service._run_live_check(
                account_id=7, email="reuse@example.test", proxy=proxy, trigger="fixture", force_refresh=True,
                refresh_driver=driver,
                config_snapshot={"refresh_at_country": "US", "auth_raw_context_enabled": False, "roxy_fallback_enabled": False},
                **options,
            )
        self.assertTrue(result["ok"], result)
        runner.assert_called_once()
        return runner.call_args.kwargs

    def test_inline_default_preserves_existing_worker_arguments(self):
        for driver in ("protocol", "rust", "browser_roxy"):
            with self.subTest(driver=driver):
                self.assertNotIn("reuse_session", self.inline(driver=driver))

    def test_inline_passes_explicit_option_only_to_supported_drivers(self):
        for driver in ("protocol", "rust", "browser_roxy"):
            with self.subTest(driver=driver):
                arguments = self.inline(driver=driver, reuse_session=False)
                if driver in {"protocol", "rust"}:
                    self.assertIs(False, arguments.get("reuse_session"))
                else:
                    self.assertNotIn("reuse_session", arguments)

    def test_worker_default_keeps_runner_arguments_unchanged_on_both_proxy_paths(self):
        for driver in ("protocol", "rust", "v2", "browser_roxy"):
            for proxy in (None, "http://fixture.example:8080"):
                with self.subTest(driver=driver, proxy=proxy):
                    self.assertNotIn("reuse_session", self.worker(driver=driver, proxy=proxy))

    def test_worker_passes_explicit_option_to_protocol_and_rust_on_both_proxy_paths(self):
        for driver in ("protocol", "rust", "v2", "browser_roxy"):
            for proxy in (None, "http://fixture.example:8080"):
                with self.subTest(driver=driver, proxy=proxy):
                    arguments = self.worker(driver=driver, proxy=proxy, reuse_session=False)
                    if driver in {"protocol", "rust", "v2"}:
                        self.assertIs(False, arguments.get("reuse_session"))
                    else:
                        self.assertNotIn("reuse_session", arguments)
