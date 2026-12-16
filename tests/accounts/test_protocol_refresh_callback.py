"""统一刷新仅在明确启用时使用有界 callback 恢复。"""
from unittest.mock import Mock, patch

from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, SESSION, ProtocolRefreshTestCase, Response, Session,
)


class ProtocolRefreshCallbackTests(ProtocolRefreshTestCase):
    def password_session(self):
        return Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })

    def test_opt_in_uses_checkpoint_and_current_live_session(self):
        from core.accounts.liveness.protocol import callback
        session, checkpoint = self.password_session(), Mock()
        with patch.object(callback, "complete_callback", return_value=SESSION) as recover:
            result = self.run_flow(session, callback_recovery=True, callback_checkpoint=checkpoint)
        self.assertTrue(result["ok"], result)
        recover.assert_called_once_with(session, CHAT + "/api/auth/callback/openai",
            referer=AUTH + "/", email=EMAIL, checkpoint=checkpoint)
        self.assertEqual(["password"], result["challenge_chain"])
        self.assertTrue(session.closed)

    def test_default_refresh_keeps_existing_callback_navigation(self):
        from core.accounts.liveness.protocol import callback
        session = self.password_session()
        with patch.object(callback, "complete_callback") as recover:
            self.assertTrue(self.run_flow(session)["ok"])
        recover.assert_not_called()
        self.assertTrue(any(url == CHAT + "/api/auth/callback/openai" for _, url, _ in session.calls))

    def test_callback_failure_keeps_completed_password_and_mfa(self):
        from core.accounts.liveness.protocol import callback
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": AUTH + "/mfa-challenge/factor"}),
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        error = callback.CallbackRecoveryError("session_fetch_failed", category="network",
            diagnostics={"operation": "session_fetch", "failure_kind": "http_error", "http_status": 503})
        with patch.object(callback, "complete_callback", side_effect=error):
            result = self.run_flow(session, callback_recovery=True)
        self.assertEqual("session_fetch_failed", result["error"])
        self.assertEqual("verified", result["password_auth_status"])
        self.assertEqual("success", result["mfa_status"])
        self.assertEqual(["password", "totp"], result["challenge_chain"])
        self.assertFalse(result["roxy_fallback_allowed"])
        self.save.assert_not_called()

    def test_required_password_does_not_accept_callback_only(self):
        from core.accounts.liveness.protocol import callback
        session = Session(landing="/not-a-password", routes={
            ("GET", AUTH + "/not-a-password"): Response(status=302, location=CHAT + "/api/auth/callback/openai"),
        })
        with patch.object(callback, "complete_callback", return_value=SESSION) as recover:
            result = self.run_flow(session, require_password=True, reuse_session=False,
                                   callback_recovery=True)
        self.assertEqual("password_verification_required", result["error"])
        recover.assert_not_called()
