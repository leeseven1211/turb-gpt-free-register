"""协议改密的恢复分支、发码时间和新会话交接。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core.accounts.password_setup import reset
from core.codex.auth_page import AuthPageResponseHeadersError
from tests.accounts.test_password_reset_protocol import _ResetSession, _Response


class PasswordResetSendObservationTests(TestCase):
    def test_normal_reset_send_contract_keeps_session_observation_without_sentinel(self):
        session = _ResetSession([_Response(200, {
            "continue_url": "/email-verification?auth_page=private-page",
            "method": "GET", "page": {"type": "email_otp_verification"},
            "oai-client-auth-session": "private-session",
        })])
        session.post = Mock(wraps=session.post)
        report = Mock()
        self.assertIsNone(reset._send_reset_otp(session, report=report))
        detail = report.call_args.kwargs["detail"]
        self.assertEqual(
            ["continue_url", "method", "oai-client-auth-session", "page"], detail["fields_present"],
        )
        self.assertEqual("email_otp_verification", detail["page_type"])
        self.assertTrue(detail["server_session_present"])
        self.assertFalse(detail["sentinel_header_present"])
        self.assertIsNone(detail["remote_error_code"])
        self.assertEqual("{}", session.post.call_args.kwargs["data"])
        self.assertFalse(session.post.call_args.kwargs["allow_redirects"])
        session.post.assert_called_once()
        self.assertNotIn("private-", repr(report.call_args))

    def test_response_observation_is_safe_and_precedes_remote_rejection(self):
        response = _Response(200, {
            "continue_url": "/email-verification?auth_page=private-page&email=private@example.test",
            "method": "POST", "page": {"type": "email_otp_verification"},
            "oai-client-auth-session": {"mode": "passwordless_signup", "token": "private-token"},
            "error": {"code": "invalid_auth_step", "message": "private-message"},
            "challenge_id": "private-challenge", "private-field": "private-value",
        })
        session = _ResetSession([response])
        session.get_auth_headers = lambda **_kwargs: {
            "OpenAI-Auth-Page": "private-page", "openai-sentinel-token": "private-sentinel",
        }
        session.post = Mock(wraps=session.post)
        report = Mock()
        with self.assertRaises(reset.ProtocolPasswordResetError):
            reset._send_reset_otp(session, report=report)
        report.assert_called_once()
        detail = report.call_args.kwargs["detail"]
        self.assertEqual(200, detail["http_status"])
        self.assertEqual("password_reset_send_otp", detail["endpoint"])
        self.assertTrue(detail["response_observed"])
        self.assertEqual("json_object", detail["body_kind"])
        self.assertEqual("email_otp_verification", detail["page_type"])
        self.assertEqual("invalid_auth_step", detail["remote_error_code"])
        self.assertEqual(["passwordless_signup"], detail["session_modes"])
        self.assertEqual("/email-verification", detail["continue_path"])
        self.assertTrue(detail["auth_page_header_present"])
        self.assertTrue(detail["sentinel_header_present"])
        self.assertTrue(detail["server_session_present"])
        self.assertTrue(detail["server_challenge_present"])
        for private in ("private-page", "private@example.test", "private-token", "private-message",
                        "private-challenge", "private-value", "private-sentinel", "private-field"):
            self.assertNotIn(private, repr(report.call_args))
        session.post.assert_called_once()

    def test_unknown_response_strings_are_not_copied_to_observation(self):
        session = _ResetSession([_Response(200, {
            "page": {"type": "private-page-type"}, "error": {"code": "private-error-code"},
            "oai-client-auth-session": {"mode": "private-mode"}, "continue_url": "https://private.example/path",
        })])
        report = Mock()
        with self.assertRaises(reset.ProtocolPasswordResetError):
            reset._send_reset_otp(session, report=report)
        detail = report.call_args.kwargs["detail"]
        self.assertEqual("other", detail["page_type"])
        self.assertEqual("other", detail["remote_error_code"])
        self.assertEqual([], detail["session_modes"])
        self.assertEqual("other", detail["continue_path"])
        self.assertNotIn("private-", repr(report.call_args))

    def test_observation_failure_does_not_retry_or_replace_response_result(self):
        for payload in ({}, {"error": {"code": "invalid_auth_step"}}):
            with self.subTest(payload=payload):
                session = _ResetSession([_Response(200, payload)])
                session.post = Mock(wraps=session.post)
                report = Mock(side_effect=RuntimeError("private-observer-failure"))
                if payload:
                    with self.assertRaises(reset.ProtocolPasswordResetError) as raised:
                        reset._send_reset_otp(session, report=report)
                    self.assertEqual("invalid_auth_step", raised.exception.cause_code)
                else:
                    self.assertIsNone(reset._send_reset_otp(session, report=report))
                session.post.assert_called_once()
                report.assert_called_once()
