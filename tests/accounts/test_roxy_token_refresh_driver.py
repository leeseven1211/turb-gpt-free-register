# -*- coding: utf-8 -*-
"""直接使用 Roxy 刷新 AT 的驱动选择、回调与失败采集回归。"""
from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from core.accounts.liveness import service as service
from core.accounts.liveness.roxy import flow as roxy_liveness
from core.operations.runtime import OperationCancelled


EMAIL = "fixture@example.test"


class RoxyRefreshDriverTests(unittest.TestCase):
    def test_proxy_error_snapshot_overrides_webdriver_attempted_https_url_without_extra_read(self):
        driver = MagicMock(current_url="https://auth.openai.com/log-in/password")
        snapshot = {"url": "chrome-error://chromewebdata/", "text": "ERR_TUNNEL_CONNECTION_FAILED"}
        self.assertEqual(roxy_liveness._browser_proxy_error(driver, snapshot=snapshot), "ERR_TUNNEL_CONNECTION_FAILED")
        driver.execute_script.assert_not_called()

    def test_proxy_error_reads_document_location_when_webdriver_keeps_attempted_url(self):
        driver = MagicMock(current_url="https://auth.openai.com/log-in/password")
        driver.execute_script.return_value = {"url": "chrome-error://chromewebdata/", "text": "ERR_PROXY_CONNECTION_FAILED"}
        self.assertEqual(roxy_liveness._browser_proxy_error(driver), "ERR_PROXY_CONNECTION_FAILED")
        driver.execute_script.assert_called_once()

    def test_proxy_error_code_in_regular_auth_page_is_not_browser_network_error(self):
        driver = MagicMock(current_url="https://auth.openai.com/log-in/password")
        driver.execute_script.return_value = {"url": driver.current_url, "text": "ERR_TUNNEL_CONNECTION_FAILED"}
        self.assertEqual(roxy_liveness._browser_proxy_error(driver), "")
        driver.execute_script.reset_mock()
        self.assertEqual(roxy_liveness._browser_proxy_error(driver, snapshot={
            "url": driver.current_url, "text": "ERR_TUNNEL_CONNECTION_FAILED",
        }), "")
        driver.execute_script.assert_not_called()

    def test_email_wait_browser_proxy_page_stops_immediately_and_keeps_submission_unknown(self):
        from core.auth.browser.browser_submission import BrowserSubmissionReceipt

        driver = MagicMock(current_url="https://auth.openai.com/log-in/password")
        receipt = BrowserSubmissionReceipt(kind="email", stage="submit_email", phase="ui_dispatched")
        driver._browser_submission_receipt = receipt
        driver._email_submission_receipt = {"id": "original"}
        snapshot = {"url": "chrome-error://chromewebdata/", "text": "ERR_TUNNEL_CONNECTION_FAILED"}

        def wait(_driver, _email, **kwargs):
            kwargs["on_page_observed"](snapshot)
            self.fail("明确浏览器代理错误页不应继续等待")

        with (
            patch.object(roxy_liveness, "_page_account_unusable_code", return_value=""),
            patch.object(roxy_liveness, "_type_email_address"),
            patch.object(roxy_liveness, "_submit_email_step"),
            patch.object(roxy_liveness, "_wait_email_submit_next_state", side_effect=wait) as waiting,
            patch.object(roxy_liveness, "_submit_email_via_browser_nextauth") as fallback,
            patch.object(roxy_liveness, "_has_access_token") as session,
        ):
            with self.assertRaisesRegex(RuntimeError, "ERR_TUNNEL_CONNECTION_FAILED") as caught:
                roxy_liveness._enter_existing_account_otp(driver, EMAIL)
        self.assertEqual(roxy_liveness._refresh_failure_cause(caught.exception, "login"),
                         ("roxy_proxy_tunnel_failed", "network"))
        waiting.assert_called_once()
        fallback.assert_not_called()
        session.assert_not_called()
        self.assertIs(driver._browser_submission_receipt, receipt)
        self.assertEqual(receipt.phase, "ui_dispatched")
        self.assertIsNone(receipt.http_status)
        self.assertEqual(driver._email_submission_receipt, {"id": "original"})

    def test_login_page_timeout_reports_specific_cause_without_changing_unknown_receipt(self):
        reporter = MagicMock()
        context = MagicMock(task_id=2, run_id=3)
        route = MagicMock(proxy_url="http://proxy.example:8080")
        route.public_dict.return_value = {"network_route": "proxy"}
        browser_result = {
            "ok": False,
            "status": "failed",
            "error_code": "roxy_login_page_timeout",
            "error": "Roxy RuntimeError: 邮箱入口未挂载且 NextAuth 兜底失败："
                     "{'ok': False, 'reason': 'nextauth_budget_exhausted', "
                     "'stage': 'timeout', 'not_dispatched': True}",
            "remote_request_started": True,
        }

        def browser(_email, **kwargs):
            kwargs["on_remote_request_started"]()
            return browser_result

        with ExitStack() as stack:
            for item in (
                patch.object(service.db, "mark_account_live_check_running", return_value=True),
                patch.object(service.db, "get_account", return_value={"email_invalid": True, "access_token": "fixture-at"}),
                patch.object(service.db, "update_account_liveness", return_value=True),
                patch.object(service, "_reporter", return_value=reporter),
                patch.object(service, "_append_log"),
                patch.object(service, "_checkpoint"),
                patch.object(service, "token_claims", return_value={}),
                patch.object(service, "_resolve_at_refresh_country", return_value=None),
                patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
                patch("core.accounts.operation_results.own_account_route",
                      side_effect=lambda _context, original_route, **_kwargs: original_route),
            ):
                stack.enter_context(item)
            refresh = stack.enter_context(patch.object(roxy_liveness, "refresh_access_token", side_effect=browser))
            result = service._run_live_check(
                account_id=1, email=EMAIL, trigger="fixture", proxy=None,
                force_refresh=True, refresh_driver="browser_roxy",
                config_snapshot={"auth_raw_context_enabled": False}, operation_context=context,
            )

        refresh.assert_called_once()
        authenticate = [call for call in reporter.stage.call_args_list
                        if call.args[:2] == ("authenticate", "failed")]
        self.assertEqual(1, len(authenticate))
        self.assertEqual("Roxy 登录页未就绪，登录预检请求超时", authenticate[0].args[2])
        reporter.finish.assert_called_once()
        summary = reporter.finish.call_args.kwargs["result_summary"]
        self.assertEqual("roxy_login_page_timeout", summary["cause_code"])
        self.assertTrue(summary["reconcile_required"])
        self.assertTrue(result["remote_request_started"])
        outcomes = [call.kwargs["outcome"] for call in context.remote_request_receipt.call_args_list]
        self.assertIn("unknown", outcomes)
        self.assertNotIn("not_submitted", outcomes)
        self.assertNotIn("rejected", outcomes)
        diagnostic = reporter.finish.call_args.kwargs["diagnostic"]
        self.assertEqual("roxy_login_page_timeout", diagnostic["primary"]["reason_code"])
        self.assertEqual("unconfirmed", diagnostic["actions"][-1]["business_result"])
        observed = next(call.kwargs["detail"]["response_observed"] for call in context.remote_request_receipt.call_args_list
                        if call.kwargs["outcome"] == "unknown")
        self.assertEqual("received" if observed else "not_received", diagnostic["actions"][-1]["response"])
        self.assertEqual(context.remote_request_started.call_args.kwargs["request_id"],
                         diagnostic["actions"][-1]["request_id"])

    def test_page_error_unknown_receipt_does_not_invent_http_response(self):
        for code, message in (
            ("password_change_required", "OpenAI 要求修改密码后重新登录"),
            ("auth_operation_timeout", "认证页面操作超时"),
            ("auth_context_missing", "登录上下文缺失，需要重新发起登录"),
            ("roxy_proxy_tunnel_failed", "浏览器代理连接失败：ERR_TUNNEL_CONNECTION_FAILED"),
            ("roxy_password_prepare_timeout", "密码表单准备超时，最后等待原因=password_value_changed"),
        ):
            for reconcile in (False, True):
                for response_observed in (None, False, True):
                    with self.subTest(code=code, reconcile=reconcile, response_observed=response_observed), ExitStack() as stack:
                        reporter = MagicMock()
                        context = MagicMock(task_id=2, run_id=3)
                        route = MagicMock(proxy_url="http://proxy.example:8080")
                        route.public_dict.return_value = {"network_route": "proxy"}
                        result = {"ok": False, "status": "failed", "error_code": code,
                                  "error": message, "reconcile_required": reconcile}
                        if response_observed is not None:
                            result["response_observed"] = response_observed

                        def browser(_email, **kwargs):
                            kwargs["on_remote_request_started"]()
                            return result

                        for item in (
                            patch.object(service.db, "mark_account_live_check_running", return_value=True),
                            patch.object(service.db, "get_account", return_value={"email_invalid": True, "access_token": "fixture-at"}),
                            patch.object(service.db, "update_account_liveness", return_value=True),
                            patch.object(service, "_reporter", return_value=reporter),
                            patch.object(service, "_append_log"),
                            patch.object(service, "_checkpoint"),
                            patch.object(service, "token_claims", return_value={}),
                            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
                            patch("core.accounts.operation_results.own_account_route",
                                  side_effect=lambda _context, original_route, **_kwargs: original_route),
                            patch.object(roxy_liveness, "refresh_access_token", side_effect=browser),
                        ):
                            stack.enter_context(item)
                        service._run_live_check(account_id=1, email=EMAIL, trigger="fixture", proxy=None,
                                                force_refresh=True, refresh_driver="browser_roxy",
                                                config_snapshot={"auth_raw_context_enabled": False, "refresh_at_country": "JP"},
                                                operation_context=context)
                        unknown = [call for call in context.remote_request_receipt.call_args_list
                                   if call.kwargs.get("outcome") == "unknown"]
                        self.assertTrue(unknown)
                        self.assertIs(unknown[0].kwargs["detail"]["response_observed"], response_observed is True)
                        failure = [call for call in reporter.stage.call_args_list if call.args[:2] == ("authenticate", "failed")]
                        self.assertEqual(failure[0].args[2], message)

    def test_driver_selection_and_frozen_snapshot_keep_browser_independent_of_protocol_version(self):
        from config import account

        with patch.object(account, "ACCOUNT_AT_REFRESH_DRIVER", "browser_roxy", create=True):
            self.assertEqual("browser_roxy", service._resolve_refresh_driver())
            for alias in ("roxy", "browser_roxy"):
                self.assertEqual("browser_roxy", service._resolve_refresh_driver(alias))
            self.assertIsNone(service._refresh_protocol_version("browser_roxy"))
            self.assertEqual("legacy", service._resolve_refresh_driver(config_snapshot={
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
            result = service.enqueue_account_live_check(account_id=1, email=EMAIL, force_refresh=True)

        self.assertTrue(result["accepted"])
        self.assertEqual("browser_roxy", submit.call_args.kwargs["refresh_driver"])
        self.assertEqual("browser_roxy", result["token_refresh_driver"])
        self.assertIsNone(result["protocol_version"])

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
                protocol = stack.enter_context(patch("core.accounts.liveness.protocol.v2.refresh_access_token"))
                legacy = stack.enter_context(patch.object(service, "check_account_liveness"))

                result = service._run_live_check(
                    account_id=1, email=EMAIL, trigger="fixture", proxy=None,
                    force_refresh=True, refresh_driver="browser_roxy",
                    config_snapshot={"auth_raw_context_enabled": False, "roxy_fallback_enabled": True},
                )

                self.assertEqual(success, result["ok"])
                self.assertEqual("browser_roxy", result["token_refresh_driver"])
                self.assertIsNone(result["protocol_version"])
                acquire.assert_called_once()
                browser.assert_called_once()
                protocol.assert_not_called()
                legacy.assert_not_called()
                self.assertTrue(any(call.args[:2] == (expected_stage, "success" if success else "failed")
                                    for call in reporter.stage.call_args_list))
                self.assertFalse(any(call.args[:2] == ("email_otp", "success") for call in reporter.stage.call_args_list))


class RoxyRefreshHookTests(unittest.TestCase):
    def test_password_prepare_deadline_keeps_specific_reason_and_unsubmitted_receipt(self):
        from core.auth.browser.browser_submission import BrowserSubmissionReceipt
        from core.auth.state_machine import StageTimeout

        driver, _, _, _, _, _ = self._context()
        receipt = BrowserSubmissionReceipt(kind="password", stage="login_password", phase="prepared")
        driver._browser_submission_receipt = receipt
        driver._password_prepare_reason = "password_value_changed"
        with patch.object(roxy_liveness, "_enter_existing_account_otp", side_effect=StageTimeout("stage exceeded shared stage timeout")):
            result = roxy_liveness.refresh_access_token(EMAIL)
        self.assertEqual(result["error_code"], "roxy_password_prepare_timeout")
        self.assertIn("password_value_changed", result["error"])
        self.assertEqual(receipt.phase, "prepared")
        self.assertNotIn("mutation_submitted", result)
        self.assertNotIn("response_observed", result)

    def _context(self, *, mode=None, failure=None):
        stack = ExitStack()
        self.addCleanup(stack.close)
        events = []
        driver = MagicMock()
        opened = SimpleNamespace(profile_id="profile-fixture", account_bound=True, debugger_address="127.0.0.1:9999")
        client = MagicMock()
        client.open_profile_for_account.return_value = opened
        debug_session = None if mode is None else SimpleNamespace(capture_mode=mode)
        for item in (
            patch.object(roxy_liveness, "available", return_value=True),
            patch.object(roxy_liveness, "check_cancelled"),
            patch.object(roxy_liveness, "RoxyBrowserClient", return_value=client),
            patch.object(roxy_liveness, "_build_driver", side_effect=lambda _opened: events.append("build") or driver),
            patch.object(roxy_liveness, "_center_browser_window"),
            patch.object(roxy_liveness, "_safe_get", side_effect=lambda *_a, **_kw: events.append("navigate")),
            patch.object(roxy_liveness, "_page_warmup"),
            patch.object(roxy_liveness, "_maybe_accept"),
            patch.object(roxy_liveness, "_page_account_unusable_code", return_value=""),
            patch.object(roxy_liveness, "_enter_existing_account_otp", side_effect=lambda *_a, **_kw: events.append("login") or "logged_in"),
            patch.object(roxy_liveness, "_fetch_chatgpt_session", side_effect=failure,
                         return_value={"accessToken": "fixture-fresh", "account": {"planType": "free"}}),
            patch.object(roxy_liveness, "_quit_driver", side_effect=lambda _driver: events.append("quit")),
            patch.object(roxy_liveness.cfg, "ROXY_KEEP_BROWSER_OPEN", False),
            patch("core.browser.roxy.profile_binding.account_profile_id_by_email", return_value="profile-fixture"),
            patch("core.codex.roxy.oauth._account_login_credentials", return_value=("fixture-password", "fixture-secret")),
            patch("core.browser.flow_policy.install_for_flow"),
            patch("core.browser.asset_policy.start_auth_asset_cache"),
            patch("core.browser.asset_policy.stop_asset_cache"),
            patch("core.browser.traffic.finish_roxy_capture"),
            patch("core.registration.debug.current_session", return_value=debug_session),
        ):
            stack.enter_context(item)
        attach = stack.enter_context(patch("core.registration.debug.attach_current_roxy", side_effect=lambda *_a: events.append("attach")))
        capture = stack.enter_context(patch("core.registration.debug.capture_current_failure", side_effect=lambda *_a: events.append("capture")))
        return driver, opened, client, events, attach, capture

    def test_available_uses_roxy_connection_even_when_registration_uses_protocol(self):
        with patch.multiple(roxy_liveness.cfg, REGISTRATION_DRIVER="protocol", ROXY_API_BASE="http://127.0.0.1:50000",
                            ROXY_API_TOKEN="fixture", ROXY_WORKSPACE_ID="fixture"):
            self.assertTrue(roxy_liveness.available())

    def test_browser_connection_and_navigation_close_before_email_login(self):
        from core.operations.runtime import CancellationToken, operation_context

        self._context()
        events = []
        token = CancellationToken(9, "fixture", lambda *_args: False)
        with (
            self.assertLogs("core.roxy_liveness", level="INFO") as captured,
            operation_context(token, reporter=lambda **event: events.append(event)),
        ):
            result = roxy_liveness.refresh_access_token(EMAIL)

        self.assertTrue(result["ok"])
        facts = [(event["stage"], event["state"]) for event in events]
        self.assertEqual(
            [
                ("browser", "running"), ("browser", "success"),
                ("page", "running"), ("page", "success"),
                ("login", "running"), ("login", "success"),
                ("refresh_token", "running"),
            ],
            facts,
        )
        for step in ("启动 Roxy 环境", "连接 Selenium", "导航至登录页", "准备登录页", "处理邮箱提交与登录挑战"):
            self.assertTrue(any(f"{step}耗时" in line for line in captured.output), step)

    def test_remote_boundary_and_authenticated_callback_use_real_result_and_http_bridge(self):
        driver, _, _, events, _, _ = self._context()
        bridge = MagicMock()
        def callback(result, session):
            self.assertIs(session, bridge)
            self.assertEqual("fixture-fresh", result["session"]["accessToken"])
            events.append("authenticated")
            return result

        with patch.object(roxy_liveness, "_authenticated_browser_session", return_value=bridge) as build_bridge:
            result = roxy_liveness.refresh_access_token(
                EMAIL, proxy="http://proxy.example:8080", context_recorder=MagicMock(),
                on_remote_request_started=lambda: events.append("boundary"), on_authenticated=callback,
            )

        self.assertTrue(result["ok"])
        self.assertLess(events.index("navigate"), events.index("boundary"))
        self.assertLess(events.index("boundary"), events.index("login"))
        self.assertLess(events.index("login"), events.index("authenticated"))
        build_bridge.assert_called_once_with(driver, "http://proxy.example:8080")
        bridge.session.close.assert_called_once()

    def test_full_debug_failure_is_attached_before_navigation_and_keeps_browser(self):
        _, opened, client, events, attach, capture = self._context(mode="full", failure=RuntimeError("fixture-failure"))

        result = roxy_liveness.refresh_access_token(EMAIL, context_recorder=MagicMock())

        self.assertFalse(result["ok"])
        self.assertTrue(result["debug_browser_kept"])
        self.assertIs(client.open_profile_for_account.call_args.kwargs["headless"], False)
        attach.assert_called_once_with(opened.debugger_address)
        self.assertLess(events.index("attach"), events.index("navigate"))
        capture.assert_called_once()
        self.assertNotIn("quit", events)
        client.cleanup_profile.assert_not_called()

    def test_email_wait_reports_actual_stage_and_imap_timeout_cause(self):
        from core.email.forward_imap import ForwardIMAPError
        from core.operations.runtime import CancellationToken, operation_context
        from core.operations.errors import classify_task_error
        from core.operations import run_log as task_run_log

        self._context(mode="full")
        events = []
        token = CancellationToken(9, "fixture", lambda *_args: False)
        stages_at_wait = []

        def fail_mail_wait(*_args, **_kwargs):
            stages_at_wait.append(task_run_log.current_context().get("stage"))
            raise ForwardIMAPError("本机 Gmail IMAP 等待验证码超时（>240s）；读取阶段耗尽总预算")

        with (
            patch.object(roxy_liveness, "_enter_existing_account_otp", return_value="otp"),
            patch.object(roxy_liveness, "_complete_otp", side_effect=fail_mail_wait),
            operation_context(token, reporter=lambda **event: events.append(event)),
        ):
            result = roxy_liveness.refresh_access_token(EMAIL)

        self.assertEqual(["email_otp"], stages_at_wait)
        self.assertTrue(any(event["stage"] == "email_otp" and event["state"] == "running" for event in events))
        self.assertEqual("email_otp_failed", result["error_code"])
        self.assertEqual("imap_error", result["auth_diagnostics"]["failure_kind"])
        info = classify_task_error(
            result["error"], task_type="token_refresh", error_code=result["error_code"],
            result_summary={**result, "cause_code": result["error_code"]},
        )
        self.assertEqual("MAIL-IMAP-001", info["display_code"])

    def test_butler_email_wait_keeps_no_mail_and_service_failures_distinct(self):
        from core.email.email_butler.client import EmailButlerClientError
        from core.operations.errors import classify_task_error

        self._context()
        cases = (
            ("inbound_code_timeout", None, "no_mail", "MAIL-OTP-002", "未收到新的验证码邮件"),
            ("inbound_code_timeout", 408, "no_mail", "MAIL-OTP-002", "未收到新的验证码邮件"),
            ("inbound_code_timeout", 503, "mailbox_error", "MAIL-OTP-READ", "验证码邮箱读取失败"),
            ("source_authentication_failed", 408, "mailbox_error", "MAIL-SOURCE-002", "验证码邮件的 OpenAI 来源认证失败或矛盾"),
            ("inbound_request_failed", 502, "mailbox_error", "MAIL-BUTLER-REQUEST-001", "Email Butler 入站取码请求失败"),
        )
        for code, status, kind, display, message in cases:
            with self.subTest(code=code, status=status):
                error = EmailButlerClientError("离线收件等待失败", error_code=code, status_code=status)
                with (
                    patch.object(roxy_liveness, "_enter_existing_account_otp", return_value="otp"),
                    patch.object(roxy_liveness, "_complete_otp", side_effect=error) as complete,
                ):
                    result = roxy_liveness.refresh_access_token(EMAIL)

                complete.assert_called_once()
                self.assertEqual("email_otp_failed", result["error_code"])
                diagnostics = service._safe_refresh_auth_diagnostics(result["auth_diagnostics"])
                self.assertEqual("roxy_email_otp", diagnostics["operation"])
                self.assertEqual("email_otp", diagnostics["cause_operation"])
                self.assertEqual(kind, diagnostics["failure_kind"])
                self.assertEqual(code, diagnostics["mailbox_error_code"])
                self.assertEqual(status, diagnostics.get("http_status"))
                info = classify_task_error(
                    result["error"], task_type="token_refresh", error_code=result["error_code"],
                    result_summary={**result, "cause_code": result["error_code"],
                                    "auth_diagnostics": diagnostics},
                )
                self.assertEqual(display, info["display_code"])
                self.assertEqual(message, info["summary"])

    def test_invalid_generic_mailbox_keeps_specific_cause_in_roxy_projection(self):
        from core.email.generic_api.client import GenericApiMailError
        from core.operations.diagnostics.adapters.accounts_health import liveness_observation
        from core.operations.errors import classify_task_error

        self._context()
        error = GenericApiMailError("邮箱失效：邮箱不存在或已撤销", error_code="email_resource_invalid")
        with (
            patch.object(roxy_liveness, "_enter_existing_account_otp", return_value="otp"),
            patch.object(roxy_liveness, "_complete_otp", side_effect=error) as waiter,
        ):
            result = roxy_liveness.refresh_access_token(EMAIL)
        waiter.assert_called_once()
        self.assertFalse(result["ok"])
        self.assertEqual("email_otp_failed", result["error_code"])
        diagnostics = service._safe_refresh_auth_diagnostics(result["auth_diagnostics"])
        self.assertEqual("email_resource_invalid", diagnostics["mailbox_error_code"])
        self.assertEqual("mailbox_error", diagnostics["failure_kind"])
        info = classify_task_error(result["error"], task_type="token_refresh", error_code=result["error_code"],
                                   result_summary={**result, "auth_diagnostics": diagnostics})
        self.assertEqual("MAIL-RESOURCE-004", info["display_code"])
        self.assertEqual("邮箱失效：邮箱不存在或已撤销", info["summary"])
        observation = liveness_observation(result, status="failed", refresh=True, diagnostics=diagnostics)
        self.assertEqual("email_resource_invalid", observation["primary"]["reason_code"])

    def test_resend_http_failure_keeps_the_send_operation_in_the_final_result(self):
        from core.auth.protocol.openai_auth import EmailOtpSendError
        from core.operations.errors import classify_task_error

        self._context()
        with (
            patch.object(roxy_liveness, "_enter_existing_account_otp", return_value="otp"),
            patch.object(roxy_liveness, "_complete_otp", side_effect=EmailOtpSendError("http_error", 429)),
        ):
            result = roxy_liveness.refresh_access_token(EMAIL)
        self.assertEqual("email_otp_send", result["auth_diagnostics"]["cause_operation"])
        info = classify_task_error(result["error"], task_type="token_refresh", error_code=result["error_code"],
            result_summary={**result, "cause_code": result["error_code"]})
        self.assertEqual("OA-OTP-SEND-429", info["display_code"])

    def test_password_login_after_leaving_otp_does_not_confirm_the_previous_email_challenge(self):
        self._context()
        page = {"url": "https://chatgpt.com/auth/login", "inputs": [{"type": "email"}], "text": "Log in"}

        def wait(*_args, **kwargs):
            kwargs["page_checkpoint"]()
            self.fail("邮箱入口应交回已有账号登录")

        with (
            patch.object(roxy_liveness, "_login_existing_account_with_recovery", side_effect=["otp", "logged_in"]) as login,
            patch.object(roxy_liveness, "_email_otp_page_state", return_value=page),
            patch.object(roxy_liveness, "wait_for_otp", side_effect=wait),
            patch.object(roxy_liveness, "_type_otp") as submit,
            patch.object(roxy_liveness, "_click_resend_email_otp") as resend,
        ):
            result = roxy_liveness.refresh_access_token(EMAIL)
        self.assertTrue(result["ok"])
        self.assertEqual(2, login.call_count)
        self.assertTrue(result["auth_facts"]["session_acquired"])
        self.assertEqual("failed", result["auth_facts"]["email_challenge"])
        submit.assert_not_called()
        resend.assert_not_called()

    def test_failure_only_capture_precedes_cleanup_without_retaining_browser(self):
        _, _, client, events, _, capture = self._context(mode="failure_only", failure=RuntimeError("fixture-failure"))

        result = roxy_liveness.refresh_access_token(EMAIL, context_recorder=MagicMock())

        self.assertFalse(result["ok"])
        capture.assert_called_once()
        self.assertLess(events.index("capture"), events.index("quit"))
        client.cleanup_profile.assert_called_once()

    def test_session_read_failure_has_explicit_cause_and_classification(self):
        from core.operations.errors import classify_task_error

        self._context(failure=TimeoutError("读取登录会话超时"))
        result = roxy_liveness.refresh_access_token(EMAIL, context_recorder=MagicMock())

        self.assertEqual("roxy_session_fetch_failed", result.get("error_code"))
        self.assertEqual("session", result.get("failure_stage"))
        info = classify_task_error(result["error"], task_type="token_refresh", error_code=result["error_code"])
        self.assertEqual("ROXY-REFRESH-005", info["display_code"])

    def test_saved_mfa_requirement_error_keeps_specific_code(self):
        from core.auth.challenge import MfaSecretMissingError

        self._context()
        with patch.object(roxy_liveness, "_enter_existing_account_otp", side_effect=MfaSecretMissingError("本地没有 2FA 密钥")):
            result = roxy_liveness.refresh_access_token(EMAIL, context_recorder=MagicMock())

        self.assertEqual("mfa_secret_missing", result.get("error_code"))
        self.assertIn("本地没有 2FA 密钥", result["error"])

    def test_browser_proxy_error_is_reported_without_losing_unknown_submission(self):
        from core.operations.errors import classify_task_error

        driver, _, _, _, _, _ = self._context(failure=RuntimeError("request_unknown: 密码提交结果未确认"))
        driver.current_url = "chrome-error://chromewebdata/"
        driver.execute_script.return_value = "このサイトにアクセスできません ERR_TUNNEL_CONNECTION_FAILED"
        result = roxy_liveness.refresh_access_token(EMAIL, context_recorder=MagicMock())

        self.assertEqual("roxy_proxy_tunnel_failed", result.get("error_code"))
        self.assertEqual("network", result.get("error_category"))
        self.assertIn("ERR_TUNNEL_CONNECTION_FAILED", result["error"])
        self.assertIn("request_unknown", result["error"])
        self.assertTrue(service._refresh_result_is_unknown(result))
        info = classify_task_error(result["error"], task_type="token_refresh", error_code=result["error_code"])
        self.assertEqual("NET-ROXY-001", info["display_code"])
        self.assertEqual("网络 / 上游服务", info["source_label"])

    def test_cancelled_debug_run_is_cleaned_without_failure_capture(self):
        _, _, client, events, _, capture = self._context(mode="full")
        with patch.object(roxy_liveness, "_enter_existing_account_otp", side_effect=OperationCancelled("模拟取消")), \
             patch.object(roxy_liveness.cfg, "ROXY_KEEP_BROWSER_OPEN", True):
            with self.assertRaises(OperationCancelled):
                roxy_liveness.refresh_access_token(EMAIL, context_recorder=MagicMock())

        capture.assert_not_called()
        self.assertIn("quit", events)
        client.cleanup_profile.assert_called_once()

    def test_window_capacity_wait_can_observe_cancel_before_opening_browser(self):
        _, _, client, events, _, capture = self._context(mode="full")
        def waiting_for_capacity(**kwargs):
            kwargs["stop_checker"]()

        client.open_profile_for_account.side_effect = waiting_for_capacity
        with patch.object(roxy_liveness, "check_cancelled", side_effect=[None, OperationCancelled("容量等待期间取消")]):
            with self.assertRaises(OperationCancelled):
                roxy_liveness.refresh_access_token(EMAIL)
        self.assertNotIn("build", events)
        capture.assert_not_called()

    def test_real_session_reader_observes_native_cancel_context(self):
        from core.auth.browser.selenium_auth import fetch_chatgpt_session

        _, _, client, events, _, capture = self._context(mode="full")
        token = SimpleNamespace(requested=lambda: "login" in events)
        with (
            patch.object(roxy_liveness, "_fetch_chatgpt_session", fetch_chatgpt_session),
            patch("core.operations.runtime.current_token", return_value=token),
        ):
            with self.assertRaises(OperationCancelled):
                roxy_liveness.refresh_access_token(EMAIL)
        self.assertIn("quit", events)
        capture.assert_not_called()
        client.cleanup_profile.assert_called_once()


if __name__ == "__main__":
    unittest.main()
