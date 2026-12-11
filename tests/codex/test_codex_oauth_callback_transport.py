"""Codex 回调状态校验及 CPA、Sub2API 响应脱敏。"""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.codex import oauth as codex_oauth


class CodexOAuthCallbackTransportTests(unittest.TestCase):
    def test_callback_log_keeps_path_without_authorization_code(self):
        path = codex_oauth._url_path_for_log(
            "http://localhost:1455/auth/callback?code=private-code&state=private-state"
        )
        self.assertEqual(path, "/auth/callback")

    def test_callback_error_does_not_echo_query(self):
        location = "http://localhost:1455/auth/callback?state=private-state&trace=private-value"
        with self.assertRaises(RuntimeError) as raised:
            codex_oauth._extract_code(location, "private-state")
        self.assertNotIn("private-state", str(raised.exception))
        self.assertNotIn("private-value", str(raised.exception))

    def test_callback_requires_present_matching_state(self):
        callback = "http://localhost:1455/auth/callback?code=private-code"
        with self.assertRaises(RuntimeError) as missing:
            codex_oauth._extract_code(callback, "expected-state")
        with self.assertRaises(RuntimeError) as mismatch:
            codex_oauth._extract_code(callback + "&state=other-state", "expected-state")
        with self.assertRaises(RuntimeError) as duplicate:
            codex_oauth._extract_code(
                callback + "&state=expected-state&state=other-state", "expected-state"
            )
        self.assertNotIn("private-code", str(missing.exception))
        self.assertNotIn("other-state", str(mismatch.exception))
        self.assertNotIn("other-state", str(duplicate.exception))
        self.assertEqual(
            codex_oauth._extract_code(callback + "&state=expected-state", "expected-state"),
            "private-code",
        )

    def test_sub2_callback_summary_excludes_unknown_payload(self):
        summary = codex_oauth._summarize_sub2_response({
            "message": "private-secret", "credential": "private-token", "success": True,
        })
        self.assertEqual(summary, "success=true")

    def test_cpa_callback_failure_keeps_retry_category_without_remote_body(self):
        response = SimpleNamespace(
            status_code=409,
            json=lambda: {"message": "timeout waiting for oauth callback private-token"},
            text="private-token",
        )
        session = Mock(request=Mock(return_value=response), close=Mock())
        with patch.object(codex_oauth, "_cpa_management_origin", return_value="https://cpa.example.test"), patch.object(
            codex_oauth, "_cpa_management_key", return_value="private-key"
        ), patch.object(codex_oauth.http_requests, "Session", return_value=session):
            with self.assertRaises(RuntimeError) as raised:
                codex_oauth._cpa_request_json("POST", "/v0/management/oauth-callback", {})
        message = str(raised.exception)
        self.assertNotIn("private-token", message)
        self.assertIn("category=oauth_callback_timeout", message)
        self.assertTrue(codex_oauth._is_cpa_callback_reauth_error(raised.exception))

    def test_sub2_failure_does_not_echo_remote_response(self):
        response = SimpleNamespace(
            status_code=502,
            json=lambda: {"detail": "private-token"},
            text="private-token",
        )
        session = Mock(request=Mock(return_value=response), close=Mock())
        with patch.object(codex_oauth, "_sub2_codex_base", return_value="https://sub2.example.test"), patch.object(
            codex_oauth, "_sub2_codex_headers", return_value={}
        ), patch.object(codex_oauth.http_requests, "Session", return_value=session):
            with self.assertRaises(RuntimeError) as raised:
                codex_oauth._sub2_codex_request_json("POST", "/callback", {})
        self.assertNotIn("private-token", str(raised.exception))
        self.assertIn("status=502", str(raised.exception))

    def test_cpa_auth_file_download_failure_does_not_echo_remote_response(self):
        response = SimpleNamespace(status_code=502, text="private-token")
        session = Mock(request=Mock(return_value=response), close=Mock())
        with patch.object(codex_oauth, "_cpa_management_origin", return_value="https://cpa.example.test"), patch.object(
            codex_oauth, "_cpa_management_key", return_value="private-key"
        ), patch.object(codex_oauth.http_requests, "Session", return_value=session):
            with self.assertRaises(RuntimeError) as raised:
                codex_oauth._cpa_request_raw("GET", "/v0/management/auth-files/download")
        self.assertNotIn("private-token", str(raised.exception))
        self.assertIn("status=502", str(raised.exception))
