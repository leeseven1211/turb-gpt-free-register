# -*- coding: utf-8 -*-
"""失效邮箱的统一密码认证；所有网络和仓储均使用离线替身。"""
from unittest.mock import Mock, patch
import unittest

from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, ProtocolRefreshTestCase, Response, Session,
)


class AccountEmailInvalidPolicyTests(unittest.TestCase):
    def test_policy_reads_account_flag_without_changing_account(self):
        from core.accounts.credentials import account_email_is_invalid

        for account, expected in (
            ({"email_invalid": True}, True), ({"email_invalid": False}, False),
            ({}, False), (None, False),
        ):
            with self.subTest(account=account), patch(
                "core.db.get_account_by_email", return_value=account,
            ) as get_account:
                self.assertIs(account_email_is_invalid(EMAIL), expected)
                get_account.assert_called_once_with(EMAIL)


class InvalidEmailProtocolLoginTests(ProtocolRefreshTestCase):
    def setUp(self):
        super().setUp()
        self.stack.enter_context(patch.object(self.protocol, "account_email_is_invalid", return_value=True))
        self.mail = self.stack.enter_context(patch.object(self.protocol, "send_email_otp"))
        self.wait = self.stack.enter_context(patch.object(self.protocol, "wait_for_otp"))

    def password_session(self, *, landing="/email-verification", routes=None):
        values = {
            ("GET", AUTH + "/email-verification"): Response({}),
            ("GET", AUTH + "/log-in/password"): Response({}),
            ("POST", AUTH + "/api/accounts/password/verify"): Response({
                "continue_url": AUTH + "/mfa-challenge/factor-fixture",
            }),
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({
                "continue_url": CHAT + "/api/auth/callback/openai",
            }),
        }
        values.update(routes or {})
        return Session(landing=landing, routes=values)

    def assert_no_mail(self, session):
        self.mail.assert_not_called()
        self.wait.assert_not_called()
        self.assertFalse(any("email-otp" in url for method, url, _ in session.calls if method == "POST"))

    def test_invalid_email_uses_password_then_totp_without_requesting_mail(self):
        session, boundary = self.password_session(), Mock()
        snapshots = []
        def completed(result, active):
            snapshots.append(dict(result))
            self.assertIs(session, active)
            self.assertFalse(active.closed)
            return result

        result = self.run_flow(session, on_remote_request_started=boundary, on_authenticated=completed)

        self.assertTrue(result["ok"], result)
        self.assertEqual("password_mfa", result["auth_method"])
        self.assertEqual("verified", snapshots[0]["password_auth_status"])
        self.assertEqual("success", result["mfa_status"])
        boundary.assert_called_once_with()
        self.assertTrue(session.closed)
        self.assert_no_mail(session)
        self.assertEqual([
            AUTH + "/api/accounts/password/verify", AUTH + "/api/accounts/mfa/issue_challenge",
            AUTH + "/api/accounts/mfa/verify",
        ], [url for method, url, _ in session.calls if method == "POST"])
        self.assertIn((AUTH + "/mfa-challenge/factor-fixture", "mfa"), session.observed)

    def test_invalid_email_without_password_does_not_start_network_or_otp(self):
        self.stack.enter_context(patch.object(self.protocol, "get_account_login_credentials", return_value=("", "")))
        with patch.object(self.protocol, "_network_preflight_with_retry") as preflight:
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")

        self.assertFalse(result["ok"])
        self.assertEqual("password_missing", result["error"])
        self.assertFalse(result["remote_request_started"])
        preflight.assert_not_called()
        self.mail.assert_not_called()
        self.wait.assert_not_called()

    def test_invalid_email_without_password_can_reuse_valid_cached_session(self):
        cached, session = self.cache(), Session()
        self.load.return_value = cached
        with patch.object(self.protocol, "BrowserSession", return_value=session), patch.object(
            self.protocol, "get_account_login_credentials", return_value=("", ""),
        ) as credentials, patch.object(self.protocol, "_network_preflight_with_retry") as preflight:
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")

        self.assertTrue(result["ok"], result)
        self.assertEqual("session_cookie", result["auth_method"])
        self.assertFalse(result["remote_request_started"])
        credentials.assert_not_called()
        preflight.assert_not_called()
        self.assertTrue(session.closed)
        self.assert_no_mail(session)

    def test_invalid_email_password_rejection_never_uses_enabled_email_fallback(self):
        session = self.password_session(landing="/log-in/password", routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"error": "incorrect password"}, status=401),
        })
        with patch.object(self.protocol, "_network_preflight_with_retry", return_value=(session, AUTH + "/authorize/start")) as preflight:
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="", allow_password_email_fallback=True)

        self.assertEqual("password_rejected", result["error"])
        self.assertEqual("rejected", result["password_auth_status"])
        self.assertIs(result["mutation_submitted"], True)
        self.assertIs(result["roxy_fallback_allowed"], False)
        self.assertEqual(1, preflight.call_count)
        self.assertTrue(session.closed)
        self.assert_no_mail(session)

    def test_invalid_email_reports_required_email_challenge_after_password(self):
        session = self.password_session(landing="/log-in/password", routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({
                "continue_url": AUTH + "/email-verification", "page": {"type": "email_verification"},
            }),
        })
        result = self.run_flow(session)

        self.assertEqual("email_verification_required", result["error"])
        self.assertEqual("verified", result["password_auth_status"])
        self.assertEqual("skipped", result["mfa_status"])
        self.assertIs(result["roxy_fallback_allowed"], False)
        self.assert_no_mail(session)
        self.assertEqual(1, sum(method == "POST" for method, _, _ in session.calls))

    def test_invalid_email_unavailable_password_route_never_waits_for_mail(self):
        for response in (Response(status=404), Response(status=302, location=AUTH + "/email-verification")):
            with self.subTest(status=response.status_code):
                session = self.password_session(routes={("GET", AUTH + "/log-in/password"): response})
                result = self.run_flow(session)

                self.assertEqual("password_login_unavailable", result["error"])
                self.assert_no_mail(session)
                self.assertFalse(any(method == "POST" for method, _, _ in session.calls))
                self.assertTrue(session.closed)

    def test_password_page_timeout_preserves_submission_boundary(self):
        from core.accounts.liveness import service

        session = self.password_session(routes={
            ("GET", AUTH + "/log-in/password"): TimeoutError("fixture-private-navigation-detail"),
        })
        result = self.run_flow(session)

        self.assertFalse(result["ok"])
        self.assertEqual("auth_navigation_failed", result["error"])
        self.assertEqual("transport_error", result["auth_diagnostics"]["failure_kind"])
        self.assertIs(result["mutation_submitted"], False)
        self.assertIs(result["action_dispatched"], False)
        self.assertTrue(result["roxy_fallback_allowed"])
        self.assertFalse(service._refresh_result_is_unknown(result))
        self.assertTrue(service._refresh_result_before_remote_boundary(result))
        self.assertFalse(any(method == "POST" for method, _, _ in session.calls))
        self.assert_no_mail(session)
        self.assertNotIn("fixture-private-navigation-detail", str(result))

    def test_password_route_http_failure_does_not_submit_password_or_mail(self):
        session = self.password_session(routes={("GET", AUTH + "/log-in/password"): Response(status=503)})
        result = self.run_flow(session)

        self.assertEqual("auth_navigation_failed", result["error"])
        self.assertEqual(503, result["auth_diagnostics"]["http_status"])
        self.assertIs(result["mutation_submitted"], False)
        self.assertIs(result["action_dispatched"], False)
        self.assertTrue(result["roxy_fallback_allowed"])
        self.assertFalse(any(method == "POST" for method, _, _ in session.calls))
        self.assert_no_mail(session)


    def test_password_route_security_response_does_not_allow_browser_retry(self):
        for status in (403, 429):
            with self.subTest(status=status):
                session = self.password_session(routes={
                    ("GET", AUTH + "/log-in/password"): Response(status=status),
                })
                result = self.run_flow(session)

                self.assertEqual("auth_navigation_failed", result["error"])
                self.assertEqual(status, result["auth_diagnostics"]["http_status"])
                self.assertIs(result["mutation_submitted"], False)
                self.assertIs(result["action_dispatched"], False)
                self.assertIs(result["roxy_fallback_allowed"], False)
                self.assertFalse(any(method == "POST" for method, _, _ in session.calls))
                self.assert_no_mail(session)


class InvalidEmailLegacyAndReceiptTests(unittest.TestCase):
    def test_legacy_entry_preserves_callbacks_when_delegating_to_canonical_refresh(self):
        from core.accounts.liveness.protocol import legacy, refresh

        supplier, boundary, authenticated, network = Mock(), Mock(), Mock(), Mock()
        expected = {"ok": True, "status": "live", "auth_method": "password_mfa"}
        with patch.object(refresh, "refresh_access_token", return_value=expected) as execute:
            result = legacy.check_account_liveness(
                EMAIL, proxy="", clear_log=False, proxy_supplier=supplier,
                on_remote_request_started=boundary, on_authenticated=authenticated,
                on_network_failure=network,
            )

        self.assertIs(expected, result)
        execute.assert_called_once_with(
            EMAIL, proxy="", proxy_supplier=supplier, on_remote_request_started=boundary,
            on_authenticated=authenticated, on_network_failure=network,
            allow_password_email_fallback=True,
        )

    def test_required_email_challenge_preserves_cause_and_confirmed_failure(self):
        from core.accounts.liveness import service

        result = {"ok": False, "status": "failed", "error": "email_verification_required",
                  "error_code": "email_verification_required", "remote_request_started": True,
                  "password_auth_status": "verified", "roxy_fallback_allowed": False}
        self.assertEqual("email_verification_required", service._safe_refresh_cause_code(result))
        self.assertTrue(service._refresh_result_is_rejected(result))
        self.assertFalse(service._refresh_result_is_unknown(result))
