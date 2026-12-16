"""明确拒绝密码后的邮箱兜底保留路线、事实与资源边界。"""
from unittest.mock import Mock, patch

from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, ProtocolRefreshTestCase, Response, Session,
)


class ProtocolRefreshFallbackTests(ProtocolRefreshTestCase):
    def rejected(self):
        session = Session(proxy="selected-route", routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"error": "incorrect password"}, status=401),
        })
        return session

    def email_session(self):
        return Session(landing="/email-verification", routes={
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })

    def test_configured_fallback_keeps_selected_proxy_and_callback_facts(self):
        from config import account as account_config
        original, fallback = self.rejected(), self.email_session()
        recorder, adapter = Mock(), Mock(side_effect=lambda value: value)
        snapshots = []
        def completed(result, active):
            snapshots.append(dict(result))
            self.assertIs(fallback, active)
            self.assertFalse(active.closed)
            return result
        with patch.object(account_config, "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK", True), patch.object(
            self.protocol, "_network_preflight_with_retry",
            side_effect=[(original, AUTH + "/authorize/start"), (fallback, AUTH + "/authorize/start")],
        ) as preflight:
            result = self.protocol.refresh_access_token(
                EMAIL, account_id=7, on_authenticated=completed,
                context_recorder=recorder, session_adapter=adapter,
            )
        self.assertTrue(result["ok"], result)
        self.assertEqual("rejected", snapshots[0]["password_auth_status"])
        self.assertTrue(snapshots[0]["fallback_used"])
        self.assertEqual("selected-route", preflight.call_args_list[1].args[1])
        self.assertEqual(1, preflight.call_args_list[1].kwargs["max_attempts"])
        self.assertNotIn("proxy_supplier", preflight.call_args_list[1].kwargs)
        self.assertEqual(2, adapter.call_count)
        self.assertTrue(original.closed)
        self.assertTrue(fallback.closed)
        recorder.finish_session.assert_any_call(original, status="failed", result_code="password_rejected")

    def test_disabled_policy_or_invalid_email_never_falls_back(self):
        from config import account as account_config
        for configured, explicit, invalid in ((False, None, False), (True, False, False), (True, True, True)):
            with self.subTest(configured=configured, explicit=explicit, invalid=invalid), patch.object(
                account_config, "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK", configured,
            ), patch.object(self.protocol, "account_email_is_invalid", return_value=invalid), patch.object(
                self.protocol, "_network_preflight_with_retry", return_value=(self.rejected(), AUTH + "/authorize/start"),
            ) as preflight:
                result = self.protocol.refresh_access_token(EMAIL, account_id=7,
                    allow_password_email_fallback=explicit)
                self.assertEqual("password_rejected", result["error"])
                self.assertEqual(1, preflight.call_count)

    def test_password_page_after_rejection_reports_passwordless_unavailable(self):
        original, fallback = self.rejected(), Session()
        with patch.object(self.protocol, "_network_preflight_with_retry", side_effect=[
            (original, AUTH + "/authorize/start"), (fallback, AUTH + "/authorize/start"),
        ]):
            result = self.protocol.refresh_access_token(EMAIL, account_id=7,
                allow_password_email_fallback=True)
        self.assertEqual("passwordless_fallback_unavailable", result["error"])
        self.assertEqual("rejected", result["password_auth_status"])
        self.assertTrue(original.closed)
        self.assertTrue(fallback.closed)

    def test_fallback_inner_diagnostics_survive(self):
        original, fallback = self.rejected(), self.email_session()
        error = self.protocol.ProtocolV2AuthError("email_otp_failed", category="email")
        error.diagnostics = {"operation": "email_otp_validate", "failure_kind": "http_error", "http_status": 503}
        with patch.object(self.protocol, "_network_preflight_with_retry", side_effect=[
            (original, AUTH + "/authorize/start"), (fallback, AUTH + "/authorize/start"),
        ]), patch.object(self.protocol, "wait_for_otp", side_effect=error):
            result = self.protocol.refresh_access_token(EMAIL, account_id=7,
                allow_password_email_fallback=True)
        self.assertEqual("password_rejected_email_fallback_failed", result["error"])
        self.assertEqual("password_email_fallback", result["auth_diagnostics"]["operation"])
        self.assertEqual("email_otp_validate", result["auth_diagnostics"]["cause_operation"])
        self.assertFalse(result["roxy_fallback_allowed"])
