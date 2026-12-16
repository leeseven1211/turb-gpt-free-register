"""AT 恢复作用域、请求次数与取消预算。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import requests

from core.network.at_transport_recovery import (
    AtRecoveryScope, AtRecoveryTimeout, current_scope, exhausted, network_failure, recover_request,
)
from tests.accounts._at_transport_support import PRIVATE, URL, response


class AtTransportScopeCases:
    def test_scope_nesting_and_failure_cleanup_do_not_leak_between_calls(self):
        outer, inner = AtRecoveryScope(), AtRecoveryScope()
        self.assertIsNone(current_scope())
        with outer.activate():
            self.assertTrue(outer.active)
            with outer.suspend():
                self.assertIsNone(current_scope())
                self.assertFalse(outer.active)
            self.assertIs(outer, current_scope())
            with self.assertRaises(ValueError), inner.activate():
                self.assertIs(inner, current_scope())
                raise ValueError("fixture")
            self.assertIs(outer, current_scope())
        self.assertIsNone(current_scope())

    def test_inactive_requests_keep_original_call_count_and_exception(self):
        error = requests.ConnectionError(PRIVATE)
        invoke = Mock(side_effect=error)
        session = SimpleNamespace(reset_transport=Mock())
        with self.assertRaises(requests.ConnectionError) as caught:
            recover_request(session, "POST", URL, invoke)
        self.assertIs(error, caught.exception)
        invoke.assert_called_once()
        session.reset_transport.assert_not_called()
        self.assertFalse(exhausted(error))

    def test_transport_retry_keeps_session_and_request_and_reports_only_safe_fields(self):
        session = SimpleNamespace(reset_transport=Mock(), blocked_until=0)
        success = response()
        invoke = Mock(side_effect=[requests.ConnectionError(PRIVATE), success])
        events = []
        checkpoint = Mock()
        scope = AtRecoveryScope(checkpoint=checkpoint, on_event=events.append)
        with scope.activate():
            returned = recover_request(session, "POST", URL, invoke)
        self.assertIs(success, returned)
        self.assertEqual(2, invoke.call_count)
        session.reset_transport.assert_called_once()
        self.assertEqual(1, scope.same_route_retries)
        self.assertTrue(scope.last_failure["recovered"])
        self.assertEqual("password_verify", events[0]["operation"])
        self.assertEqual(1, events[0]["retry_attempt"])
        self.assertNotIn(PRIVATE, str(events))
        self.assertNotIn("fixture=", str(events))
        self.assertGreater(checkpoint.call_count, 2)

    def test_two_transport_failures_preserve_original_exception_and_exhaustion(self):
        first, final = requests.ConnectionError("first"), requests.ReadTimeout(PRIVATE)
        invoke = Mock(side_effect=[first, final])
        scope = AtRecoveryScope()
        with scope.activate(), self.assertRaises(requests.ReadTimeout) as caught:
            recover_request(SimpleNamespace(blocked_until=0), "POST", URL, invoke)
        self.assertIs(final, caught.exception)
        self.assertEqual(PRIVATE, str(final))
        with scope.activate():
            self.assertTrue(exhausted(final))
            wrapper = RuntimeError("wrapped")
            wrapper.__cause__ = final
            self.assertTrue(exhausted(wrapper))
        self.assertFalse(exhausted(final))
        self.assertEqual(2, invoke.call_count)
        self.assertTrue(scope.last_failure["same_route_retry_exhausted"])

    def test_temporary_http_retries_once_and_marks_final_response(self):
        for status in (408, 500, 502, 503, 504, 520, 521, 522, 523, 524):
            with self.subTest(status=status):
                first, final = response(status), response(status)
                invoke = Mock(side_effect=[first, final])
                session = SimpleNamespace(reset_transport=Mock())
                scope = AtRecoveryScope()
                with scope.activate():
                    self.assertIs(final, recover_request(session, "GET", URL, invoke))
                    self.assertTrue(exhausted(final))
                    error = requests.HTTPError("fixture", response=final)
                    self.assertTrue(exhausted(error))
                first.close.assert_called_once()
                final.close.assert_not_called()
                session.reset_transport.assert_not_called()
                self.assertEqual(2, invoke.call_count)

    def test_business_status_and_business_error_body_never_retry(self):
        for status, body in ((403, "{}"), (429, "{}"), (401, "{}"),
                             (503, '{"error":{"code":"invalid_password","type":"authentication_error"}}'),
                             (503, '{"error":{"code":"invalid_password","type":"server_error"}}')):
            with self.subTest(status=status, body=body):
                original = response(status, body)
                invoke = Mock(return_value=original)
                with AtRecoveryScope().activate():
                    self.assertIs(original, recover_request(SimpleNamespace(), "POST", URL, invoke))
                invoke.assert_called_once()

    def test_scope_does_not_recover_external_services_or_plain_runtime_text(self):
        for url, error in (("https://mailbox.example.test/inbound/code", requests.ConnectionError(PRIVATE)),
                           (URL, RuntimeError("timeout proxy connection " + PRIVATE))):
            with self.subTest(url=url), AtRecoveryScope().activate():
                invoke = Mock(side_effect=error)
                with self.assertRaises(type(error)):
                    recover_request(SimpleNamespace(), "GET", url, invoke)
                invoke.assert_called_once()

    def test_dynamic_path_is_templated_and_cookie_circuit_is_not_cleared(self):
        session = SimpleNamespace(reset_transport=Mock(), blocked_until=99999999999)
        invoke = Mock(side_effect=[requests.ConnectionError(PRIVATE), response()])
        scope = AtRecoveryScope()
        with scope.activate():
            recover_request(session, "GET", "https://auth.openai.com/mfa-challenge/private-factor?code=private", invoke)
        self.assertEqual("/mfa-challenge/<factor>", scope.last_failure["target_path"])
        self.assertNotIn("private-factor", str(scope.last_failure))
        session.reset_transport.assert_not_called()

    def test_budget_expiry_and_cancellation_do_not_retry(self):
        from core.auth.state_machine import StageTimeout

        with patch("core.network.at_transport_recovery.time.monotonic", return_value=10):
            scope = AtRecoveryScope(deadline=9)
            with self.assertRaises(AtRecoveryTimeout):
                with scope.activate():
                    self.fail("已过截止时间的作用域不得执行请求")
        self.assertIsNone(current_scope())
        error = AtRecoveryTimeout("fixture")
        self.assertIsNone(network_failure(error=error))
        stage_error = StageTimeout("fixture-stage-budget")
        wrapper = RuntimeError("fixture-wrapper")
        wrapper.__cause__ = stage_error
        for error in (stage_error, wrapper):
            self.assertIsNone(network_failure(error=error))
            invoke = Mock(side_effect=error)
            with AtRecoveryScope().activate(), self.assertRaises(type(error)):
                recover_request(SimpleNamespace(), "GET", URL, invoke)
            invoke.assert_called_once()
        scope = AtRecoveryScope(checkpoint=Mock(side_effect=ValueError("cancel-fixture")))
        with self.assertRaisesRegex(ValueError, "cancel-fixture"):
            with scope.activate():
                pass
        self.assertIsNone(current_scope())

    def test_browser_session_recalculates_deadline_for_each_actual_attempt(self):
        from core.auth.protocol.session import BrowserSession

        session = BrowserSession.__new__(BrowserSession)
        session.session = SimpleNamespace(timeout=90)
        session.reset_transport = Mock()
        bounded = []

        def actual(*_args, **kwargs):
            bounded.append(session._bounded_request_kwargs(kwargs)["timeout"])
            if len(bounded) == 1:
                raise requests.ConnectionError("fixture")
            return response()

        session._get_once = Mock(side_effect=actual)
        scope = AtRecoveryScope(deadline=30)
        with patch("core.network.at_transport_recovery.time.monotonic", side_effect=[10, 10, 10, 11, 12, 13, 14, 15, 16, 17]), scope.activate():
            self.assertEqual(200, session.get(URL).status_code)
        self.assertEqual(2, len(bounded))
        self.assertGreater(bounded[0], bounded[1])

