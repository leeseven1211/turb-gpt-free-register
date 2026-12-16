"""补密码和候选验证使用统一认证时保留密码证据与缓存提交边界。"""
import json
from unittest.mock import Mock, patch

from core.accounts.password_setup import auth, reset
from core.accounts.credentials import get_account_login_credentials
from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, ProtocolRefreshTestCase, Response, Session,
)


class PasswordUnifiedAuthTests(ProtocolRefreshTestCase):
    def verify(self, session, **kwargs):
        with patch.object(self.protocol, "get_account_login_credentials", side_effect=get_account_login_credentials), patch(
            "core.accounts.liveness.service._refresh_execution_runner", return_value=self.protocol.refresh_access_token,
        ), patch.object(self.protocol, "_network_preflight_with_retry", return_value=(session, AUTH + "/authorize/start")):
            return reset._run_password_verification(
                EMAIL, "Candidate-password-42", account=self.target, proxy="", proxy_supplier=None,
                refresh_driver="protocol", **kwargs,
            )

    def test_protocol_candidate_submits_current_password_and_defers_cache_commit(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        result = self.verify(session)
        self.assertTrue(reset._password_verification_accepted(result), result)
        password_posts = [json.loads(options["data"]) for method, url, options in session.calls
                          if method == "POST" and url.endswith("/password/verify")]
        self.assertEqual([{"password": "Candidate-password-42"}], password_posts)
        self.assertIn("_protocol_session", result)
        self.assertTrue(session.closed)
        self.load.assert_not_called()
        self.save.assert_not_called()

    def test_protocol_candidate_cannot_succeed_with_only_email_otp(self):
        session = Session(landing="/email-verification", routes={
            ("GET", AUTH + "/log-in/password"): Response(status=302, location=AUTH + "/email-verification"),
        })
        with patch.object(self.protocol, "send_email_otp") as send:
            result = self.verify(session)
        self.assertEqual("password_verification_required", result["error"])
        self.assertFalse(reset._password_verification_accepted(result))
        send.assert_not_called()
        self.load.assert_not_called()
        self.save.assert_not_called()

    def test_protocol_candidate_rejection_never_starts_email_fallback(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"error": "incorrect password"}, status=401),
        })
        result = self.verify(session)
        self.assertEqual("password_rejected", result["error"])
        self.assertFalse(reset._password_verification_accepted(result))
        self.assertEqual(1, sum(method == "POST" for method, _, _ in session.calls))
        self.save.assert_not_called()

    def test_new_candidate_request_normalizes_python_aliases_with_required_evidence(self):
        for driver in ("protocol", "legacy", "v1", "protocol_v2", "v3", "protocol_v3"):
            with self.subTest(driver=driver):
                observed = {}
                def runner(email, **options):
                    observed.update(options)
                    self.assertEqual(("Candidate-password-42", ""), get_account_login_credentials(email))
                    return {"ok": True, "password_auth_status": "verified", "auth_method": "password"}
                with patch("core.accounts.liveness.service._refresh_execution_runner", return_value=runner) as choose:
                    reset._run_password_verification(EMAIL, "Candidate-password-42", account=self.target,
                        proxy="", proxy_supplier=None, identity={"device_id": "retained"}, refresh_driver=driver)
                choose.assert_called_once_with("protocol")
                self.assertFalse(observed["reuse_session"])
                self.assertFalse(observed["persist_session"])
                self.assertTrue(observed["require_password"])
                self.assertFalse(observed["allow_password_email_fallback"])
                self.assertEqual({"device_id": "retained"}, observed["identity"])

    def test_rust_candidate_keeps_native_arguments_and_independent_selection(self):
        runner = Mock(return_value={"ok": True})
        with patch("core.accounts.liveness.service._refresh_execution_runner", return_value=runner) as choose:
            reset._run_password_verification(EMAIL, "Candidate-password-42", account=self.target,
                proxy="", proxy_supplier=None, refresh_driver="rust")
        choose.assert_called_once_with("rust")
        self.assertFalse(runner.call_args.kwargs["reuse_session"])
        self.assertFalse(runner.call_args.kwargs["persist_session"])
        self.assertNotIn("require_password", runner.call_args.kwargs)

    def test_password_setup_continuation_owns_first_cache_save(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        def complete(result, active):
            self.assertIs(session, active)
            self.assertFalse(active.closed)
            self.save.assert_not_called()
            self.assertEqual("verified", result["password_auth_status"])
            return {"ok": True, "continued": True}
        with patch.object(auth, "get_account_login_credentials", return_value=("saved-password", "")), patch.object(
            self.protocol, "_network_preflight_with_retry", return_value=(session, AUTH + "/authorize/start"),
        ):
            result = auth.refresh_access_token(EMAIL, proxy="", on_authenticated=complete)
        self.assertTrue(result["continued"])
        self.assertTrue(session.closed)
        self.load.assert_not_called()
        self.save.assert_not_called()
