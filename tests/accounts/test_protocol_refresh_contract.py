"""统一刷新入口的候选密码、会话续接与持久化契约。"""
from unittest.mock import Mock, patch

from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, ProtocolRefreshTestCase, Response, Session,
)


class ProtocolRefreshContractTests(ProtocolRefreshTestCase):
    def password_session(self):
        return Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })

    def test_required_password_rejects_session_reuse_before_storage_or_network(self):
        with patch.object(self.protocol.db, "get_account") as lookup:
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, require_password=True)
        self.assertEqual("password_verification_requires_fresh_session", result["error"])
        lookup.assert_not_called()
        self.load.assert_not_called()

    def test_required_password_without_cache_records_real_password_success(self):
        session = self.password_session()
        result = self.run_flow(session, require_password=True, reuse_session=False, persist_session=False)
        self.assertTrue(result["ok"], result)
        self.assertEqual("verified", result["password_auth_status"])
        self.assertFalse(result["session_reused"])
        self.load.assert_not_called()
        self.save.assert_not_called()
        self.assertIn("_protocol_session", result)

    def test_required_password_rejects_otp_only_before_sending_mail(self):
        session = Session(landing="/email-verification", routes={
            ("GET", AUTH + "/log-in/password"): Response(status=302, location=AUTH + "/email-verification"),
        })
        with patch.object(self.protocol, "send_email_otp") as send:
            result = self.run_flow(session, require_password=True, reuse_session=False)
        self.assertEqual("password_verification_required", result["error"])
        send.assert_not_called()
        self.save.assert_not_called()

    def test_required_password_rejection_cannot_fallback_to_email(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"error": "incorrect password"}, status=401),
        })
        with patch.object(self.protocol, "send_email_otp") as send:
            result = self.run_flow(session, require_password=True, reuse_session=False,
                                   allow_password_email_fallback=True)
        self.assertEqual("password_rejected", result["error"])
        self.assertEqual("rejected", result["password_auth_status"])
        send.assert_not_called()
        self.assertEqual(1, len([item for item in session.calls if item[0] == "POST"]))

    def test_adapter_runs_before_auth_and_callback_uses_same_live_session(self):
        session = self.password_session()
        calls = []
        def adapter(raw):
            self.assertFalse(raw.calls)
            calls.append("adapter")
            return raw
        def started():
            calls.append("started")
        def callback(result, active):
            self.assertIs(session, active)
            self.assertFalse(active.closed)
            self.assertEqual("verified", result["password_auth_status"])
            calls.append("callback")
            return {**result, "continued": True}
        result = self.run_flow(session, session_adapter=adapter,
                               on_remote_request_started=started, on_authenticated=callback)
        self.assertTrue(result["continued"])
        self.assertEqual(["adapter", "started", "callback"], calls)
        self.assertTrue(session.closed)

    def test_persist_false_never_saves_before_callback(self):
        session = self.password_session()
        def callback(result, active):
            self.save.assert_not_called()
            self.assertFalse(active.closed)
            self.assertIn("_protocol_session", result)
            return result
        self.assertTrue(self.run_flow(session, persist_session=False,
                                      on_authenticated=callback)["ok"])
        self.save.assert_not_called()

    def test_network_failure_observer_gets_original_preflight_exception(self):
        error = ConnectionError("private route")
        observed = Mock()
        with patch.object(self.protocol, "_network_preflight_with_retry", side_effect=error):
            result = self.protocol.refresh_access_token(EMAIL, account_id=7,
                                                        on_network_failure=observed)
        self.assertEqual("network_preflight_failed", result["error"])
        observed.assert_called_once_with(error)

    def test_adapter_failure_closes_preflight_session(self):
        session = self.password_session()
        def adapter(_):
            raise ValueError("private adapter")
        result = self.run_flow(session, session_adapter=adapter)
        self.assertEqual("network_preflight_failed", result["error"])
        self.assertTrue(session.closed)
