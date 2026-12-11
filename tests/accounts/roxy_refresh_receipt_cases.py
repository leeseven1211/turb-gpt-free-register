"""Roxy 刷新 AT 的远端边界、未知回执和代理错误证据。"""
from contextlib import ExitStack
from unittest.mock import MagicMock, patch

from core.accounts.liveness import service
from core.accounts.liveness.roxy import flow as roxy_liveness
from tests.accounts.roxy_refresh_support import EMAIL


class RoxyRefreshDriverReceiptCases:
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


class RoxyRefreshHookReceiptCases:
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
