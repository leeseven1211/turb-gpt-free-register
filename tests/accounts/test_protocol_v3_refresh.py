# -*- coding: utf-8 -*-
"""统一协议刷新的离线回归。"""
import base64
import json
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, SESSION, ProtocolRefreshTestCase, Response, Session,
)


class ProtocolV3RefreshTests(ProtocolRefreshTestCase):
    def test_password_email_and_nested_mfa_challenges_complete_in_order(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": AUTH + "/email-verification"}),
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({"page": {"type": "mfa_challenge"}, "oai-client-auth-session": {"mfa_challenge_factors": [{"id": "factor-1", "factor_type": "totp"}]}}),
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        result = self.run_flow(session)
        self.assertTrue(result["ok"], result)
        self.assertEqual("protocol", result["live_check_driver"])
        self.assertEqual("password_email_otp_mfa", result["auth_method"])
        self.assertEqual(["/api/accounts/password/verify", "/api/accounts/email-otp/validate", "/api/accounts/mfa/issue_challenge", "/api/accounts/mfa/verify"],
                         [url.removeprefix(AUTH) for method, url, _ in session.calls if method == "POST"])
        self.assertTrue(session.closed)

    def test_direct_mfa_uses_factor_from_url(self):
        session = Session(landing="/mfa-challenge/factor-2", routes={
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        self.assertTrue(self.run_flow(session)["ok"])

    def test_mfa_advances_auth_page_context_before_issue(self):
        page = AUTH + "/mfa-challenge/factor-1?auth_page=page-token"
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({
                "page": {"type": "mfa_challenge", "payload": {"factor_id": "factor-1"}},
                "continue_url": page,
            }),
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        self.assertTrue(self.run_flow(session)["ok"])
        self.assertIn((page, "mfa"), session.observed)

    def test_profile_page_is_rejected_without_creating_account(self):
        session = Session(landing="/about-you")
        self.assertEqual("account_profile_required", self.run_flow(session)["error"])
        self.assertFalse(any(method == "POST" for method, _, _ in session.calls))

    def test_unknown_password_submission_does_not_send_otp_or_retry(self):
        session = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): TimeoutError("fixture secret must stay private")})
        result = self.run_flow(session)
        self.assertEqual("password_result_unknown", result["error"])
        self.assertTrue(result["reconcile_required"])
        self.assertFalse(result["roxy_fallback_allowed"])
        self.assertEqual(1, len([item for item in session.calls if item[0] == "POST"]))
        self.assertNotIn("fixture secret", json.dumps(result))

    def test_repeated_challenge_stops_after_one_password_submit(self):
        session = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": AUTH + "/log-in/password"})})
        self.assertEqual("auth_challenge_loop", self.run_flow(session)["error"])
        self.assertEqual(1, len([item for item in session.calls if item[0] == "POST"]))

    def test_cancelled_callback_propagates_without_becoming_auth_failure(self):
        from core.operations.runtime import OperationCancelled
        session = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"})})
        with self.assertRaises(OperationCancelled):
            self.run_flow(session, on_authenticated=lambda *_: (_ for _ in ()).throw(OperationCancelled("stopped")))
        self.assertTrue(session.closed)

    def test_context_cleanup_failure_does_not_discard_valid_at(self):
        from unittest.mock import Mock
        session = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"})})
        recorder = Mock()
        recorder.finish_session.side_effect = RuntimeError("private-diagnostic-data")
        result = self.run_flow(session, context_recorder=recorder)
        self.assertTrue(result["ok"], result)
        self.assertTrue(session.closed)

    def test_missing_totp_secret_is_a_configuration_error(self):
        self.stack.enter_context(patch.object(self.protocol, "get_account_login_credentials", return_value=("fixture-password", "")))
        session = Session(landing="/mfa-challenge/factor-2")
        result = self.run_flow(session)
        self.assertEqual("mfa_secret_missing", result["error"])
        self.assertFalse(any(method == "POST" for method, _, _ in session.calls))

    def test_v2_helpers_do_not_swallow_cancel_or_lease_control_exceptions(self):
        from core.auth.protocol import auth_steps
        from core.operations.runtime import OperationCancelled
        from core.operations.task_gateway import OperationLeaseLost
        for exception in (OperationCancelled, OperationLeaseLost):
            for boundary in ("sentinel", "password_post", "email_post", "mfa_post", "workspace_post"):
                with self.subTest(exception=exception.__name__, boundary=boundary), ExitStack() as stack:
                    control = exception("control-signal")
                    if boundary == "email_post":
                        session = Session(landing="/email-verification", routes={
                            ("GET", AUTH + "/log-in/password"): Response(status=302, location=AUTH + "/email-verification"),
                            ("POST", AUTH + "/api/accounts/email-otp/validate"): control,
                        })
                    elif boundary == "mfa_post":
                        session = Session(landing="/mfa-challenge/factor", routes={("POST", AUTH + "/api/accounts/mfa/issue_challenge"): control})
                    elif boundary == "workspace_post":
                        session = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"page": {"type": "workspace"}, "oai-client-auth-session": {"workspaces": [{"id": "a-1"}]}}), ("POST", AUTH + "/api/accounts/workspace/select"): control})
                    else:
                        session = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): control})
                    if boundary == "sentinel":
                        stack.enter_context(patch.object(auth_steps, "request_sentinel_token", side_effect=control))
                    with self.assertRaises(exception) as raised:
                        self.run_flow(session)
                    self.assertIs(control, raised.exception)
                    self.assertTrue(session.closed)

    def test_mfa_rejection_preserves_verified_password_and_email_stages(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": AUTH + "/email-verification"}),
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({"page": {"type": "mfa_challenge"}, "oai-client-auth-session": {"mfa_challenge_factors": [{"id": "factor-1", "factor_type": "totp"}]}}),
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({"error": "invalid code"}, status=400),
        })
        result = self.run_flow(session)
        self.assertFalse(result["ok"])
        self.assertEqual("mfa_rejected", result["error"])
        self.assertEqual("verified", result["password_auth_status"])
        self.assertEqual("success", result["email_otp_status"])
        self.assertEqual("failed", result["mfa_status"])
        self.assertEqual("password_email_otp_mfa", result["auth_method"])
        self.assertEqual(["password", "email_otp", "totp"], result["auth"]["challenge_chain"])

    def test_session_fetch_failure_does_not_erase_completed_mfa(self):
        session = Session(landing="/mfa-challenge/factor", routes={
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
            ("GET", CHAT + "/api/auth/session"): Response({}, status=503),
        })
        result = self.run_flow(session)
        self.assertFalse(result["ok"])
        self.assertEqual("session_fetch_failed", result["error"])
        self.assertEqual("success", result["mfa_status"])
        self.assertEqual("skipped", result["password_auth_status"])


class PasswordResetRequiredClassificationTests(unittest.TestCase):
    def test_password_reset_required_is_a_known_auth_state_not_unknown_submission(self):
        from core.auth.protocol.auth_errors import _request_error

        class E(Exception):
            response = Response({"error": {"code": "password_reset_required"}}, status=401)

        error = _request_error(E(), operation="password_verify")
        self.assertEqual("password_change_required", error.code)
        self.assertTrue(error.response_observed)
        self.assertFalse(error.reconcile_required)
