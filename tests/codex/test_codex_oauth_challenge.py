"""Codex Protocol 登录挑战和主流程分支的本地响应模拟。"""
import base64
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.codex import oauth as codex_oauth


class CodexOAuthChallengeTests(unittest.TestCase):
    def _submit_with_response(self, payload, *, status_code=200):
        response = SimpleNamespace(status_code=status_code, json=lambda: payload)
        with patch.object(codex_oauth, "request_sentinel_token", return_value={}), patch.object(
            codex_oauth, "build_sentinel_header", return_value=("sentinel", None)
        ), patch.object(codex_oauth, "_post_json", return_value=response), patch.object(
            codex_oauth.time, "time", return_value=100.0
        ), patch.object(codex_oauth, "navigate_email_otp_send") as send:
            step = codex_oauth._submit_email(object(), "account@example.test")
        return step, send

    def _run_after_login(
        self, step, next_url, *, follow_result=None, otp_payload=None,
        phone_payload=None, workspace_payload=None, workspace_cookie=None,
    ):
        callback = "http://localhost:1455/auth/callback?code=private-code&state=state"
        otp_provider = Mock(return_value="123456")
        with ExitStack() as stack:
            browser = stack.enter_context(patch.object(codex_oauth, "BrowserSession"))
            browser.return_value.session.cookies.jar = (
                [SimpleNamespace(name="oai-client-auth-session", value=workspace_cookie)]
                if workspace_cookie else []
            )
            browser.return_value.session.cookies.get.return_value = None
            browser.return_value._codex_auth_session_payload = workspace_payload or {}
            stack.enter_context(patch.object(codex_oauth, "check_cancelled"))
            stack.enter_context(patch.object(codex_oauth, "report_stage"))
            stack.enter_context(patch.object(codex_oauth, "human_delay"))
            stack.enter_context(patch.object(codex_oauth, "_codex_auth_url_source", return_value="local"))
            stack.enter_context(patch.object(codex_oauth, "_generate_pkce", return_value=("verifier", "challenge")))
            stack.enter_context(patch.object(codex_oauth, "_generate_state", return_value="state"))
            stack.enter_context(patch.object(codex_oauth, "network_preflight"))
            stack.enter_context(patch.object(codex_oauth, "_bootstrap_authorize"))
            stack.enter_context(patch.object(
                codex_oauth, "_submit_email", return_value=(step, next_url, 100.0)
            ))
            if follow_result is not None:
                stack.enter_context(patch.object(
                    codex_oauth, "_follow_login_continue_step", return_value=follow_result
                ))
            if otp_payload is not None:
                stack.enter_context(patch.object(
                    codex_oauth, "_submit_email_otp", return_value=otp_payload
                ))
            select = stack.enter_context(patch.object(
                codex_oauth, "_select_workspace_and_get_callback", return_value=callback
            ))
            phone = stack.enter_context(patch.object(codex_oauth, "_do_phone_verification"))
            if phone_payload is not None:
                phone.return_value = phone_payload
            stack.enter_context(patch.object(
                codex_oauth, "exchange_codex_token", side_effect=RuntimeError("换 token 前模拟停止")
            ))
            result = codex_oauth.run_codex_oauth(
                "account@example.test", otp_provider=otp_provider,
                proxy="", force=True, driver_override="protocol",
            )
        return result, select, phone, otp_provider

    def test_direct_email_verification_waits_without_extra_send(self):
        result, send = self._submit_with_response({
            "page": {"type": "email_verification"},
            "continue_url": "/email-verification",
        })
        self.assertEqual(result, ("verify", "/email-verification", 100.0))
        send.assert_not_called()

    def test_email_send_follows_only_confirmed_auth_route(self):
        result, send = self._submit_with_response({
            "page": {"type": "email_otp_send"},
            "continue_url": "/api/accounts/email-otp/send",
        })
        self.assertEqual(result, ("verify", "", 100.0))
        send.assert_called_once_with(
            unittest.mock.ANY,
            continue_url="/api/accounts/email-otp/send",
            referer="https://auth.openai.com/log-in",
        )

    def test_password_challenge_does_not_wait_or_send_email(self):
        result, send = self._submit_with_response({
            "page": {"type": "login_password"},
            "continue_url": "/log-in/password",
        })
        self.assertEqual(result, ("password", "/log-in/password", 100.0))
        send.assert_not_called()

    def test_workspace_select_is_reserved_for_existing_post_flow(self):
        result, send = self._submit_with_response({
            "continue_url": "/api/accounts/workspace/select",
        })
        self.assertEqual(result, ("workspace", "", 100.0))
        send.assert_not_called()

    def test_continue_json_callback_needs_no_workspace_cookie(self):
        callback = "http://localhost:1455/auth/callback?code=private-code&state=state"
        response = SimpleNamespace(
            status_code=200,
            url="https://auth.openai.com/api/accounts/continue",
            headers={},
            json=lambda: {"continue_url": callback},
        )
        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=response),
            session=SimpleNamespace(cookies=SimpleNamespace(jar=[], get=lambda _key: None)),
        )
        with self.assertLogs(codex_oauth.logger, level="INFO") as captured:
            step, url = codex_oauth._follow_login_continue_step(
                session, "/api/accounts/continue", "state"
            )
        self.assertEqual((step, url), ("callback", callback))
        diagnostic = "\n".join(captured.output)
        self.assertIn("status=200", diagnostic)
        self.assertIn("page_type=unknown", diagnostic)
        self.assertIn("path=/api/accounts/continue", diagnostic)
        self.assertIn("cookie=False cache=False", diagnostic)
        self.assertNotIn("private-code", diagnostic)
        self.assertNotIn("state=state", diagnostic)
        session.get.assert_called_once()

    def test_continue_json_workspace_requires_explicit_selection(self):
        response = SimpleNamespace(
            status_code=200,
            url="https://auth.openai.com/api/accounts/continue",
            headers={},
            json=lambda: {"continue_url": "/api/accounts/workspace/select"},
        )
        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=response),
        )
        self.assertEqual(
            codex_oauth._follow_login_continue_step(session, "/api/accounts/continue", "state"),
            ("workspace", ""),
        )
        session.get.assert_called_once()

    def test_continue_phone_challenge_does_not_get_send_endpoint(self):
        response = SimpleNamespace(
            status_code=200,
            url="https://auth.openai.com/api/accounts/continue",
            headers={},
            json=lambda: {"continue_url": "/api/accounts/add-phone/send"},
        )
        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=response),
        )
        self.assertEqual(
            codex_oauth._follow_login_continue_step(session, "/api/accounts/continue", "state"),
            ("phone", ""),
        )
        session.get.assert_called_once()

    def test_continue_consent_without_next_step_stops_before_workspace(self):
        result, select, phone, _ = self._run_after_login(
            "continue", "/api/accounts/continue", follow_result=("consent", ""),
        )
        self.assertEqual(result["status"], "failed")
        self.assertIn("需使用浏览器驱动", result["message"])
        self.assertNotIn("private-code", result["message"])
        self.assertEqual(result["cause_code"], "codex_consent_unverifiable")
        self.assertEqual(result["auth_diagnostics"]["operation"], "consent")
        select.assert_not_called()
        phone.assert_not_called()

    def test_consent_confirmed_workspace_reaches_selection_in_main_flow(self):
        _, select, phone, _ = self._run_after_login(
            "continue", "/sign-in-with-chatgpt/codex/consent",
            follow_result=("workspace", "confirmed-workspace"),
        )
        self.assertEqual(select.call_args.kwargs, {
            "workspace_id": "confirmed-workspace", "phone_enabled": None,
        })
        phone.assert_not_called()

    def test_direct_callback_skips_workspace_selection(self):
        callback = "http://localhost:1455/auth/callback?code=private-code&state=state"
        result, select, phone, _ = self._run_after_login(
            "continue", "/api/accounts/continue", follow_result=("callback", callback),
        )
        self.assertEqual(result["status"], "failed")
        self.assertIn("换 token 前模拟停止", result["message"])
        select.assert_not_called()
        phone.assert_not_called()

    def test_only_explicit_workspace_step_selects_workspace(self):
        result, select, phone, _ = self._run_after_login("workspace", "")
        self.assertEqual(result["status"], "failed")
        select.assert_called_once()
        phone.assert_not_called()

    def test_empty_phone_response_without_workspace_stops_safely(self):
        result, select, phone, _ = self._run_after_login(
            "phone", "/add-phone", phone_payload={},
        )
        self.assertEqual(result["status"], "failed")
        self.assertIn("未确认后续地址或工作区", result["message"])
        select.assert_not_called()
        phone.assert_called_once()

    def test_empty_phone_response_uses_existing_workspace_id(self):
        cookie = base64.urlsafe_b64encode(
            b'{"workspaces":[{"id":"workspace-1"}]}'
        ).decode().rstrip("=") + ".payload.signature"
        for source, options in (
            ("cache", {"workspace_payload": {"workspaces": [{"id": "workspace-1"}]}}),
            ("cookie", {"workspace_cookie": cookie}),
        ):
            with self.subTest(source=source):
                result, select, phone, _ = self._run_after_login(
                    "phone", "/add-phone", phone_payload={}, **options,
                )
                self.assertEqual(result["status"], "failed")
                self.assertIn("换 token 前模拟停止", result["message"])
                select.assert_called_once()
                phone.assert_called_once()

    def test_empty_email_otp_response_does_not_trigger_phone_provider(self):
        result, select, phone, otp_provider = self._run_after_login(
            "verify", "/email-verification", otp_payload={},
        )
        self.assertEqual(result["status"], "failed")
        self.assertIn("未返回明确下一步", result["message"])
        otp_provider.assert_called_once()
        select.assert_not_called()
        phone.assert_not_called()

    def test_phone_verification_logs_omit_number_and_activation(self):
        response = SimpleNamespace(status_code=200, text="", json=lambda: {})
        with patch.object(codex_oauth.sms_provider, "_http", return_value=Mock()), patch.object(
            codex_oauth.sms_provider, "acquire_number", return_value=("private-activation", "15550000000")
        ), patch.object(codex_oauth.sms_provider, "set_status"), patch.object(
            codex_oauth.sms_provider, "wait_for_sms_code", return_value="123456"
        ), patch.object(codex_oauth.sms_provider, "complete"), patch.object(
            codex_oauth, "_post_json", side_effect=[response, response]
        ), patch.object(codex_oauth, "_sms_provider_name", return_value="mock"), patch.object(
            codex_oauth, "check_cancelled"
        ), self.assertLogs(codex_oauth.logger, level="INFO") as captured:
            self.assertEqual(codex_oauth._do_phone_verification(Mock()), {})
        diagnostic = "\n".join(captured.output)
        self.assertIn("provider=mock", diagnostic)
        self.assertNotIn("15550000000", diagnostic)
        self.assertNotIn("private-activation", diagnostic)

    def test_unknown_or_conflicting_step_does_not_send_email(self):
        for payload in (
            {},
            {"page": {"type": "email_otp_send"}},
            {"continue_url": "https://auth.openai.com:bad/email-verification"},
            {"page": {"type": "login_password"}, "continue_url": "/api/accounts/email-otp/send"},
            {"page": {"type": "phone_verification"}, "continue_url": "/sign-in-with-chatgpt/codex/consent"},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(RuntimeError) as raised:
                    self._submit_with_response(payload)
                self.assertNotIn("untrusted.example", str(raised.exception))
