"""Roxy 刷新 AT 的浏览器生命周期、认证步骤和故障诊断。"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core.accounts.liveness import service
from core.accounts.liveness.roxy import flow as roxy_liveness
from core.operations.runtime import OperationCancelled
from tests.accounts.roxy_refresh_support import EMAIL


class RoxyRefreshBrowserHookCases:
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
