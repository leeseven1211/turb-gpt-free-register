"""AT 网络与业务结果的分类边界。"""
from types import SimpleNamespace
from unittest.mock import Mock

import requests
import wreq

from core.network.at_transport_recovery import (
    AtRecoveryScope, network_failure, recover_request, result_network_failure,
)
from tests.accounts._at_transport_support import PRIVATE, URL, _wreq_exc, response


class AtTransportClassificationCases:
    def test_curl_transport_failure_after_partial_success_headers_recovers_once(self):
        for status in (200, 302, 503):
            with self.subTest(status=status):
                partial = response(status)
                error = _wreq_exc(wreq.exceptions.TimeoutError, "离线复现：已收到响应头但正文尚未完成", code=28, response=partial)
                invoke = Mock(side_effect=error)
                scope = AtRecoveryScope()
                with scope.activate(), self.assertRaises(wreq.exceptions.TimeoutError):
                    recover_request(SimpleNamespace(), "GET", "https://chatgpt.com/auth/login", invoke)
                self.assertEqual(2, invoke.call_count)
                self.assertEqual(1, scope.same_route_retries)
                self.assertEqual("transport_error", scope.last_failure["failure_kind"])
                self.assertEqual(28, scope.last_failure["curl_error_code"])
                self.assertEqual(status, scope.last_failure["http_status"])
                self.assertIs(True, scope.last_failure["response_observed"])

    def test_partial_response_keeps_business_and_restriction_exclusions(self):
        for status, body in (
            (400, "{}"), (401, "{}"), (403, "{}"), (409, "{}"), (422, "{}"), (429, "{}"),
            (200, '{"error":{"code":"invalid_password","type":"server_error"}}'),
            (503, '{"error":{"code":"invalid_password","type":"server_error"}}'),
        ):
            with self.subTest(status=status, body=body):
                error = _wreq_exc(wreq.exceptions.TimeoutError, "离线业务边界", code=28, response=response(status, body))
                self.assertIsNone(network_failure(error=error))
                invoke = Mock(side_effect=error)
                scope = AtRecoveryScope()
                with scope.activate(), self.assertRaises(wreq.exceptions.TimeoutError):
                    recover_request(SimpleNamespace(), "GET", URL, invoke)
                invoke.assert_called_once()
                self.assertEqual(0, scope.same_route_retries)
                self.assertIsNone(scope.pending_network_failure)

    def test_v2_runtime_wrapper_keeps_partial_200_timeout_available_for_route_recovery(self):
        partial = response(200)
        error = _wreq_exc(wreq.exceptions.TimeoutError, "离线复现真实预检包装", code=28, response=partial)
        scope = AtRecoveryScope()
        with scope.activate():
            with self.assertRaises(wreq.exceptions.TimeoutError):
                recover_request(SimpleNamespace(), "GET", "https://chatgpt.com/auth/login", Mock(side_effect=error))
            wrapped = {"ok": False, "error": "network_preflight_failed", "auth_diagnostics": {
                "operation": "network_preflight", "failure_kind": "runtime_exception",
                "exception_type": "TimeoutError", "http_status": 200, "response_observed": True,
            }}
            failure = result_network_failure(wrapped)
            self.assertEqual("transport_error", failure["failure_kind"])
            self.assertEqual(200, failure["http_status"])
            self.assertIs(True, failure["response_observed"])
            self.assertEqual(28, failure["curl_error_code"])
            self.assertEqual(1, scope.same_route_retries)
            self.assertTrue(failure["same_route_retry_exhausted"])

    def test_structured_transport_diagnostics_preserve_partial_response_evidence(self):
        for status in (200, 302, 503):
            with self.subTest(status=status):
                failure = result_network_failure({"ok": False, "error": "session_fetch_failed", "auth_diagnostics": {
                    "operation": "session_fetch", "failure_kind": "transport_error", "exception_type": "TimeoutError",
                    "curl_error_code": 28, "http_status": status, "response_observed": True,
                }})
                self.assertEqual("transport_error", failure["failure_kind"])
                self.assertEqual(status, failure["http_status"])
                self.assertIs(True, failure["response_observed"])

    def test_network_classification_uses_real_error_types_and_numeric_curl_codes(self):
        for error in (requests.ConnectionError(PRIVATE), requests.ReadTimeout(PRIVATE),
                      ConnectionRefusedError(PRIVATE), _wreq_exc(wreq.exceptions.ConnectionError, PRIVATE, code=56)):
            with self.subTest(error=type(error).__name__):
                diagnostic = network_failure(error=error)
                self.assertEqual("transport_error", diagnostic["failure_kind"])
                self.assertNotIn(PRIVATE, str(diagnostic))
        for error in (RuntimeError("curl: (56) connection timeout"), ValueError("proxy failure")):
            self.assertIsNone(network_failure(error=error))

    def test_mailbox_failures_never_trigger_openai_proxy_recovery(self):
        from core.email.email_butler.client import EmailButlerClientError

        for code in ("inbound_code_timeout", "source_authentication_failed", "inbound_request_failed"):
            error = EmailButlerClientError(PRIVATE, error_code=code)
            error.__cause__ = requests.ReadTimeout(PRIVATE)
            self.assertIsNone(network_failure(error=error))
            wrapped = RuntimeError("wrapped mailbox failure")
            wrapped.__cause__ = error
            self.assertIsNone(network_failure(error=wrapped))
            send_failure = requests.ConnectionError("current OpenAI send failure")
            send_failure.__context__ = error
            self.assertEqual("transport_error", network_failure(error=send_failure)["failure_kind"])
            with AtRecoveryScope(last_failure={"failure_kind": "transport_error"}).activate():
                self.assertIsNone(result_network_failure({"ok": False, "error": "email_otp_failed", "auth_diagnostics": {
                    "operation": "email_otp", "failure_kind": "transport_error", "mailbox_error_code": code,
                    "exception_type": "ReadTimeout",
                }}))

    def test_safe_roxy_network_evidence_is_supported_including_otp_submission(self):
        for operation, network_error in (("roxy_login", "ERR_CONNECTION_RESET"),
                                         ("roxy_email_otp", "Failed to fetch"),
                                         ("roxy_session", "ERR_CERT_DATE_INVALID")):
            with self.subTest(operation=operation):
                info = result_network_failure({"ok": False, "error_code": "roxy_login_failed", "auth_diagnostics": {
                    "operation": operation, "failure_kind": "transport_error", "network_error": network_error,
                }})
                self.assertIsNotNone(info)
                self.assertEqual(network_error, info["network_error"])

    def test_v3_cached_session_http_failure_uses_the_actual_driver_contract(self):
        from core.accounts.liveness.protocol import v3

        for status in (503, 403, 429):
            with self.subTest(status=status):
                session = SimpleNamespace(get=Mock(return_value=response(status)),
                                          get_nextauth_headers=lambda **_kwargs: {})
                with AtRecoveryScope().activate(), self.assertRaises(v3.ProtocolV2AuthError) as caught:
                    v3._read_session(session, cached=True)
                error = caught.exception
                self.assertEqual("cached_session_http_failed", error.code)
                self.assertNotIn("failure_kind", error.diagnostics)
                result = {"ok": False, "error": error.code, "auth_diagnostics": error.diagnostics}
                failure = result_network_failure(result)
                if status == 503:
                    self.assertEqual(503, failure["http_status"])
                else:
                    self.assertIsNone(failure)

    def test_driver_generic_http_wrapper_preserves_latest_business_response_exclusion(self):
        from core.accounts.liveness.protocol import v3

        for later_kind in ("http_error", "transport_error"):
            with self.subTest(later_kind=later_kind):
                original = response(503, '{"error":{"code":"invalid_password","type":"server_error"}}')
                invoke = Mock(return_value=original)
                transport = SimpleNamespace()
                session = SimpleNamespace(
                    get=lambda url, **_kwargs: recover_request(transport, "GET", url, invoke),
                    get_nextauth_headers=lambda **_kwargs: {},
                )
                scope = AtRecoveryScope()
                with scope.activate():
                    with self.assertRaises(v3.ProtocolV2AuthError) as caught:
                        v3._read_session(session, cached=True)
                    error = caught.exception
                    self.assertEqual("cached_session_http_failed", error.code)
                    self.assertEqual(503, error.diagnostics["http_status"])
                    self.assertNotIn("auth_error", error.diagnostics)
                    self.assertIsNone(result_network_failure({
                        "ok": False, "error": error.code, "auth_diagnostics": error.diagnostics,
                    }))
                    invoke.assert_called_once()

                    if later_kind == "http_error":
                        invoke.side_effect = [response(503), response(503)]
                    else:
                        invoke.side_effect = [requests.ConnectionError("fixture-first"),
                                              requests.ConnectionError("fixture-final")]
                    with self.assertRaises(v3.ProtocolV2AuthError) as caught:
                        v3._read_session(session, cached=True)
                    error = caught.exception
                    failure = result_network_failure({
                        "ok": False, "error": error.code, "auth_diagnostics": error.diagnostics,
                    })
                    self.assertEqual(later_kind, failure["failure_kind"])
                    self.assertEqual(3, invoke.call_count)

    def test_business_and_invalid_response_override_old_scope_network_failure(self):
        scope = AtRecoveryScope(last_failure={"failure_kind": "transport_error", "exception_type": "ConnectionError"})
        with scope.activate():
            for code in ("password_rejected", "mfa_rejected", "source_authentication_failed", "session_invalid_response",
                         "roxy_profile_open_failed", "unknown_business_fixture"):
                with self.subTest(code=code):
                    self.assertIsNone(result_network_failure({"ok": False, "error": code}))
            self.assertIsNotNone(result_network_failure({"ok": False, "error": "protocol_v3_unknown_error"}))
            self.assertIsNone(result_network_failure({"ok": True}))
            self.assertIsNone(result_network_failure({"ok": False, "error": "protocol_network_error", "http_status": 429}))
            self.assertIsNone(result_network_failure({"ok": False, "error": "unknown_business_fixture", "http_status": 503}))
            self.assertIsNone(result_network_failure({"ok": False, "error": "password_result_unknown", "auth_diagnostics": {
                "operation": "password_verify", "failure_kind": "http_error", "http_status": 503,
                "auth_error": {"code": "invalid_password", "type": "server_error"},
            }}))
            scope.last_failure["recovered"] = True
            self.assertIsNone(result_network_failure({"ok": False, "error": "protocol_v3_unknown_error"}))

    def test_later_success_or_business_response_prevents_stale_network_evidence(self):
        for later in (response(200), response(403)):
            with self.subTest(status=later.status_code):
                scope = AtRecoveryScope()
                with scope.activate():
                    with self.assertRaises(requests.ConnectionError):
                        recover_request(SimpleNamespace(), "POST", URL,
                                        Mock(side_effect=requests.ConnectionError("fixture-optional-bootstrap")))
                    previous = dict(scope.last_failure)
                    self.assertIsNotNone(scope.pending_network_failure)
                    self.assertIsNotNone(result_network_failure({"ok": False, "error": "protocol_v2_unknown_error"}))
                    recover_request(SimpleNamespace(), "GET", "https://chatgpt.com/api/auth/csrf", Mock(return_value=later))
                    self.assertEqual(previous, scope.last_failure)
                    self.assertIsNone(scope.pending_network_failure)
                    self.assertIsNone(result_network_failure({"ok": False, "error": "protocol_v2_unknown_error"}))

