"""普通邮箱的密码入口探测、邮件取码与 callback 顺序。"""
import json
from unittest.mock import Mock, patch

from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, SESSION, ProtocolRefreshTestCase, Response, Session,
)


PASSWORD_URL = AUTH + "/log-in/password"
EMAIL_URL = AUTH + "/email-verification"
CALLBACK_URL = CHAT + "/api/auth/callback/openai"


class ProtocolPasswordProbeEdgesTests(ProtocolRefreshTestCase):
    def email_session(self, password_route):
        return Session(landing="/email-verification", routes={
            ("GET", PASSWORD_URL): password_route,
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({
                "continue_url": CALLBACK_URL,
            }),
        })

    def password_mfa_session(self):
        return Session(landing="/email-verification", routes={
            ("GET", PASSWORD_URL): Response({}),
            ("POST", AUTH + "/api/accounts/password/verify"): Response({
                "continue_url": AUTH + "/mfa-challenge/factor-fixture",
            }),
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({
                "continue_url": CALLBACK_URL,
            }),
        })

    def assert_probed_once_before_submission(self, session):
        calls = [(method, url) for method, url, _ in session.calls]
        self.assertEqual([
            ("GET", AUTH + "/authorize/start"),
            ("GET", EMAIL_URL),
            ("GET", PASSWORD_URL),
        ], calls[:3])
        self.assertEqual(1, calls.count(("GET", PASSWORD_URL)))
        self.assertTrue(session.closed)

    def test_redirect_back_to_email_or_trusted_404_keeps_one_password_probe(self):
        for name, response in (
            ("email_redirect", Response(status=302, location=EMAIL_URL)),
            ("standard_route_404", Response(status=404)),
        ):
            with self.subTest(case=name), patch.object(
                self.protocol, "send_email_otp",
            ) as send, patch.object(
                self.protocol, "wait_for_otp", return_value="654321",
            ) as wait:
                session = self.email_session(response)
                result = self.run_flow(session)

                self.assertTrue(result["ok"], result)
                self.assertEqual("email_otp", result["auth_method"])
                self.assertEqual("skipped", result["password_auth_status"])
                self.assert_probed_once_before_submission(session)
                self.assertEqual([AUTH + "/api/accounts/email-otp/validate"], [
                    url for method, url, _ in session.calls if method == "POST"
                ])
                send.assert_called_once_with(session)
                self.assertEqual(EMAIL, wait.call_args.args[0])

    def test_probe_http_failure_or_timeout_does_not_request_or_validate_mail(self):
        for name, failure in (
            ("http_503", Response(status=503)),
            ("timeout", TimeoutError("fixture-private-navigation-detail")),
        ):
            with self.subTest(case=name), patch.object(
                self.protocol, "send_email_otp",
            ) as send, patch.object(self.protocol, "wait_for_otp") as wait:
                session = self.email_session(failure)
                result = self.run_flow(session)

                self.assertFalse(result["ok"], result)
                self.assertTrue(result.get("error"))
                self.assertNotIn("fixture-private-navigation-detail", str(result))
                self.assert_probed_once_before_submission(session)
                self.assertFalse(any(method == "POST" for method, _, _ in session.calls))
                send.assert_not_called()
                wait.assert_not_called()
        self.save.assert_not_called()

    def test_untrusted_redirect_is_not_a_missing_standard_password_route(self):
        session = self.email_session(Response(
            status=302, location="https://other.example/log-in/password",
        ))
        with patch.object(self.protocol, "send_email_otp") as send, patch.object(
            self.protocol, "wait_for_otp",
        ) as wait:
            result = self.run_flow(session)

        self.assertEqual("untrusted_auth_url", result["error"])
        self.assert_probed_once_before_submission(session)
        self.assertFalse(any(method == "POST" for method, _, _ in session.calls))
        self.assertFalse(any(url.startswith("https://other.example") for _, url, _ in session.calls))
        send.assert_not_called()
        wait.assert_not_called()

    def test_standard_password_then_mfa_submits_saved_credentials_without_mail(self):
        session = self.password_mfa_session()
        with patch.object(self.protocol, "send_email_otp") as send, patch.object(
            self.protocol, "wait_for_otp",
        ) as wait:
            result = self.run_flow(session)

        self.assertTrue(result["ok"], result)
        self.assertEqual("password_mfa", result["auth_method"])
        self.assertEqual("verified", result["password_auth_status"])
        self.assertEqual("success", result["mfa_status"])
        self.assert_probed_once_before_submission(session)
        submissions = [(url, json.loads(kwargs["data"]))
                       for method, url, kwargs in session.calls if method == "POST"]
        self.assertEqual([
            (AUTH + "/api/accounts/password/verify", {"password": "fixture-password"}),
            (AUTH + "/api/accounts/mfa/issue_challenge", {
                "id": "factor-fixture", "type": "totp", "force_fresh_challenge": False,
            }),
            (AUTH + "/api/accounts/mfa/verify", {
                "id": "factor-fixture", "type": "totp", "code": "123456",
            }),
        ], submissions)
        send.assert_not_called()
        wait.assert_not_called()

    def test_callback_recovery_keeps_password_probe_and_current_session(self):
        from core.accounts.liveness.protocol import callback

        session, checkpoint = self.password_mfa_session(), Mock()
        observed = []

        def recover(active, url, **kwargs):
            observed.append((active, active.closed))
            return SESSION

        with patch.object(callback, "complete_callback", side_effect=recover) as complete, patch.object(
            self.protocol, "send_email_otp",
        ) as send, patch.object(self.protocol, "wait_for_otp") as wait:
            result = self.run_flow(session, callback_recovery=True, callback_checkpoint=checkpoint)

        self.assertTrue(result["ok"], result)
        self.assertEqual(["password", "totp"], result["challenge_chain"])
        self.assert_probed_once_before_submission(session)
        complete.assert_called_once_with(
            session, CALLBACK_URL, referer=AUTH + "/", email=EMAIL, checkpoint=checkpoint,
        )
        self.assertEqual([(session, False)], observed)
        send.assert_not_called()
        wait.assert_not_called()

    def test_without_saved_password_uses_email_directly_without_legacy_flow(self):
        from core.accounts.liveness.protocol import legacy

        session = self.email_session(Response({}))
        with patch.object(
            self.protocol, "get_account_login_credentials", return_value=("", ""),
        ), patch.object(legacy, "check_account_liveness") as old_flow:
            result = self.run_flow(session)

        self.assertTrue(result["ok"], result)
        self.assertEqual("email_otp", result["auth_method"])
        self.assertFalse(any(url == PASSWORD_URL for _, url, _ in session.calls))
        self.assertEqual([AUTH + "/api/accounts/email-otp/validate"], [
            url for method, url, _ in session.calls if method == "POST"
        ])
        old_flow.assert_not_called()
        self.assertTrue(session.closed)
