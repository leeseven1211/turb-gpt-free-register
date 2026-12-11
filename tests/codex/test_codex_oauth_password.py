"""Codex 已有密码、MFA 与登录提交结果的本地响应模拟。"""
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.codex import oauth as codex_oauth


class CodexOAuthPasswordTests(unittest.TestCase):
    def test_saved_password_can_continue_without_email_otp(self):
        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=SimpleNamespace(
                status_code=200, url="https://auth.openai.com/log-in/password"
            )),
        )
        with patch("core.accounts.credentials.get_account_login_credentials", return_value=("private-password", "")), patch(
            "core.accounts.liveness.protocol.v2._password_verify",
            return_value={"continue_url": "/api/accounts/continue"},
        ) as verify:
            step = codex_oauth._verify_saved_login_password(
                session, "account@example.test", "/log-in/password?state=opaque"
            )
        self.assertEqual(step[0:2], ("continue", "/api/accounts/continue"))
        verify.assert_called_once_with(session, "private-password")
        self.assertEqual(
            session.get.call_args.args[0],
            "https://auth.openai.com/log-in/password?state=opaque",
        )

    def test_saved_password_mfa_uses_existing_totp_protocol(self):
        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=SimpleNamespace(
                status_code=200, url="https://auth.openai.com/log-in/password"
            )),
        )
        password_result = {
            "page": {"type": "mfa_challenge", "payload": {"factor_id": "factor-1"}},
            "continue_url": "/mfa-challenge/factor-1",
        }
        with patch("core.accounts.credentials.get_account_login_credentials", return_value=("private-password", "private-secret")), patch(
            "core.accounts.liveness.protocol.v2._password_verify", return_value=password_result,
        ), patch("core.accounts.liveness.protocol.v2._mfa_issue_challenge") as issue, patch(
            "core.accounts.liveness.protocol.v2._totp_code", return_value="123456"
        ), patch("core.accounts.liveness.protocol.v2._mfa_verify", return_value={
            "continue_url": "/api/accounts/continue",
            "auth_session": {
                "workspaces": [{"id": "workspace-1", "private": "do-not-cache"}],
                "private": "do-not-cache",
            },
        }) as verify, patch.object(codex_oauth, "report_stage"), patch.object(
            codex_oauth, "check_cancelled"
        ):
            step = codex_oauth._verify_saved_login_password(
                session, "account@example.test", "/log-in/password"
            )
        self.assertEqual(step[0:2], ("continue", "/api/accounts/continue"))
        issue.assert_called_once_with(session, "factor-1")
        verify.assert_called_once_with(session, "factor-1", "123456")
        self.assertEqual(session._codex_auth_session_payload, {
            "workspaces": [{"id": "workspace-1"}],
        })

    def test_password_response_caches_only_workspace_id(self):
        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=SimpleNamespace(
                status_code=200, url="https://auth.openai.com/log-in/password"
            )),
        )
        password_result = {
            "continue_url": "/api/accounts/continue",
            "auth_session": {
                "workspaces": [{"id": "workspace-1", "private": "do-not-cache"}],
                "private": "do-not-cache",
            },
        }
        with patch("core.accounts.liveness.protocol.v2._password_verify", return_value=password_result):
            step = codex_oauth._verify_saved_login_password(
                session, "account@example.test", "/log-in/password",
                login_password="private-password",
            )
        self.assertEqual(step[0], "continue")
        self.assertEqual(session._codex_auth_session_payload, {
            "workspaces": [{"id": "workspace-1"}],
        })

    def test_new_registration_credentials_need_no_database_read(self):
        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=SimpleNamespace(
                status_code=200, url="https://auth.openai.com/log-in/password"
            )),
        )
        password_result = {
            "page": {"type": "mfa_challenge", "payload": {"factor_id": "factor-1"}},
            "continue_url": "/mfa-challenge/factor-1",
        }
        with patch("core.accounts.credentials.get_account_login_credentials") as saved, patch(
            "core.accounts.liveness.protocol.v2._password_verify", return_value=password_result
        ) as password_verify, patch(
            "core.accounts.liveness.protocol.v2._mfa_issue_challenge"
        ), patch("core.accounts.liveness.protocol.v2._totp_code", return_value="123456") as totp_code, patch(
            "core.accounts.liveness.protocol.v2._mfa_verify", return_value={
                "continue_url": "/api/accounts/continue"
            }
        ), patch.object(codex_oauth, "report_stage"), patch.object(codex_oauth, "check_cancelled"):
            step = codex_oauth._verify_saved_login_password(
                session, "account@example.test", "/log-in/password",
                login_password="Password!123", login_totp_secret="private-secret",
            )
        self.assertEqual(step[0:2], ("continue", "/api/accounts/continue"))
        password_verify.assert_called_once_with(session, "Password!123")
        totp_code.assert_called_once_with("private-secret")
        saved.assert_not_called()

    def test_password_result_unknown_is_not_classified_as_failed(self):
        from core.accounts.liveness.protocol.v2 import ProtocolV2AuthError

        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=SimpleNamespace(
                status_code=200, url="https://auth.openai.com/log-in/password"
            )),
        )
        with patch(
            "core.accounts.liveness.protocol.v2._password_verify",
            side_effect=ProtocolV2AuthError("password_result_unknown"),
        ):
            with self.assertRaises(codex_oauth.CodexAuthResultUnknown):
                codex_oauth._verify_saved_login_password(
                    session, "account@example.test", "/log-in/password",
                    login_password="Password!123",
                )

    def test_email_otp_rejection_does_not_echo_code_or_response(self):
        response = SimpleNamespace(
            status_code=400,
            text="private response 123456",
            json=lambda: {"error": {"code": "invalid_code"}},
        )
        with patch.object(codex_oauth, "request_sentinel_token", return_value={}), patch.object(
            codex_oauth, "build_sentinel_header", return_value=("sentinel", None)
        ), patch.object(codex_oauth, "_post_json", return_value=response):
            with self.assertRaises(RuntimeError) as raised:
                codex_oauth._submit_email_otp(object(), "123456")
        self.assertNotIn("123456", str(raised.exception))
        self.assertNotIn("private response", str(raised.exception))

    def test_password_continue_skips_otp_and_phone_waiters(self):
        otp_provider = Mock()
        with ExitStack() as stack:
            stack.enter_context(patch.object(codex_oauth, "BrowserSession"))
            stack.enter_context(patch.object(codex_oauth, "check_cancelled"))
            stack.enter_context(patch.object(codex_oauth, "report_stage"))
            stack.enter_context(patch.object(codex_oauth, "human_delay"))
            stack.enter_context(patch.object(codex_oauth, "_codex_auth_url_source", return_value="local"))
            stack.enter_context(patch.object(codex_oauth, "_generate_pkce", return_value=("verifier", "challenge")))
            stack.enter_context(patch.object(codex_oauth, "_generate_state", return_value="state"))
            stack.enter_context(patch.object(codex_oauth, "network_preflight"))
            stack.enter_context(patch.object(codex_oauth, "_bootstrap_authorize"))
            stack.enter_context(patch.object(
                codex_oauth, "_submit_email", return_value=("password", "/log-in/password", 100.0)
            ))
            stack.enter_context(patch.object(
                codex_oauth, "_verify_saved_login_password",
                return_value=("continue", "/api/accounts/continue", 101.0),
            ))
            stack.enter_context(patch.object(
                codex_oauth, "_follow_login_continue_step", side_effect=RuntimeError("授权后续模拟停止")
            ))
            submit_otp = stack.enter_context(patch.object(codex_oauth, "_submit_email_otp"))
            phone = stack.enter_context(patch.object(codex_oauth, "_do_phone_verification"))
            result = codex_oauth.run_codex_oauth(
                "account@example.test",
                otp_provider=otp_provider,
                proxy="",
                force=True,
                driver_override="protocol",
            )
        self.assertEqual(result["status"], "failed")
        self.assertIn("授权后续模拟停止", result["message"])
        otp_provider.assert_not_called()
        submit_otp.assert_not_called()
        phone.assert_not_called()

    def test_password_post_unknown_requires_reconciliation(self):
        otp_provider = Mock()
        with ExitStack() as stack:
            stack.enter_context(patch.object(codex_oauth, "BrowserSession"))
            stack.enter_context(patch.object(codex_oauth, "check_cancelled"))
            stack.enter_context(patch.object(codex_oauth, "report_stage"))
            stack.enter_context(patch.object(codex_oauth, "human_delay"))
            stack.enter_context(patch.object(codex_oauth, "_codex_auth_url_source", return_value="local"))
            stack.enter_context(patch.object(codex_oauth, "_generate_pkce", return_value=("verifier", "challenge")))
            stack.enter_context(patch.object(codex_oauth, "_generate_state", return_value="state"))
            stack.enter_context(patch.object(codex_oauth, "network_preflight"))
            stack.enter_context(patch.object(codex_oauth, "_bootstrap_authorize"))
            stack.enter_context(patch.object(
                codex_oauth, "_submit_email", return_value=("password", "/log-in/password", 100.0)
            ))
            stack.enter_context(patch.object(
                codex_oauth, "_verify_saved_login_password",
                side_effect=codex_oauth.CodexAuthResultUnknown("结果未知"),
            ))
            submit_otp = stack.enter_context(patch.object(codex_oauth, "_submit_email_otp"))
            phone = stack.enter_context(patch.object(codex_oauth, "_do_phone_verification"))
            result = codex_oauth.run_codex_oauth(
                "account@example.test", otp_provider=otp_provider,
                proxy="", force=True, driver_override="protocol",
            )
        self.assertEqual(result["status"], "attention_required")
        self.assertEqual(result["outcome"], "request_unknown")
        self.assertTrue(result["reconcile_required"])
        otp_provider.assert_not_called()
        submit_otp.assert_not_called()
        phone.assert_not_called()
