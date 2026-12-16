"""任务结算控制信号跨认证、缓存及收尾边界保持原对象。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, ProtocolRefreshTestCase, Response, Session,
)


def signals():
    from core.operations import task_gateway as gateway
    return (
        gateway.OperationSettlementPending("pending"),
        gateway.OperationSettlementConflict("conflict"),
        gateway.OperationSettlementFenced("fenced"),
        gateway.OperationResourceCleanupPending(cleanup=object(), resource_identity="route:fixture"),
    )


class ProtocolRefreshControlTests(ProtocolRefreshTestCase):
    def password_session(self):
        return Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })

    def assert_signal(self, signal, invoke):
        with self.assertRaises(type(signal)) as raised:
            invoke()
        self.assertIs(signal, raised.exception)

    def test_callback_adapter_and_cache_controls_escape_unchanged(self):
        boundaries = ("callback", "adapter", "cache_load", "cache_save", "profile_save",
                      "cache_invalidate", "cached_supplier", "cached_transport", "cached_read", "cached_adapter")
        for boundary in boundaries:
            for signal in signals():
                with self.subTest(boundary=boundary, signal=type(signal).__name__), ExitStack() as stack:
                    session = self.password_session()
                    options = {"allow_password_email_fallback": False}
                    self.load.return_value = None
                    self.load.side_effect = None
                    self.save.side_effect = None
                    if boundary == "callback":
                        options["on_authenticated"] = Mock(side_effect=signal)
                    elif boundary == "adapter":
                        options["session_adapter"] = Mock(side_effect=signal)
                    elif boundary == "cache_load":
                        stack.enter_context(patch.object(self.protocol.protocol_sessions, "load_session", side_effect=signal))
                    elif boundary == "cache_save":
                        stack.enter_context(patch.object(self.protocol.protocol_sessions, "save_session", side_effect=signal))
                    elif boundary == "profile_save":
                        stack.enter_context(patch.object(self.protocol.device_profiles, "remember_session", side_effect=signal))
                    else:
                        self.load.return_value = self.cache()
                        if boundary == "cache_invalidate":
                            self.load.return_value["cookies"] = [{"domain": "untrusted.example.test"}]
                            stack.enter_context(patch.object(self.protocol.protocol_sessions, "invalidate_session", side_effect=signal))
                        elif boundary == "cached_supplier":
                            options["proxy_supplier"] = Mock(side_effect=signal)
                        elif boundary == "cached_transport":
                            stack.enter_context(patch.object(self.protocol, "BrowserSession", side_effect=signal))
                        elif boundary == "cached_read":
                            session.routes[("GET", CHAT + "/api/auth/session")] = signal
                        elif boundary == "cached_adapter":
                            options["session_adapter"] = Mock(side_effect=signal)
                        if boundary != "cached_transport":
                            stack.enter_context(patch.object(self.protocol, "BrowserSession", return_value=session))
                    self.assert_signal(signal, lambda: self.run_flow(session, **options))

    def test_successful_cleanup_control_propagates_and_connection_still_closes(self):
        for boundary in ("finish", "close"):
            for signal in signals():
                with self.subTest(boundary=boundary, signal=type(signal).__name__):
                    session, recorder = self.password_session(), Mock()
                    if boundary == "finish":
                        recorder.finish_session.side_effect = signal
                    else:
                        session.session.close = Mock(side_effect=signal)
                    self.assert_signal(signal, lambda: self.run_flow(session, context_recorder=recorder))
                    if boundary == "finish":
                        self.assertTrue(session.closed)
                    else:
                        session.session.close.assert_called_once()

    def test_primary_control_is_not_replaced_by_cleanup_control(self):
        for primary in signals():
            with self.subTest(primary=type(primary).__name__):
                session, recorder = self.password_session(), Mock()
                recorder.finish_session.side_effect = signals()[1]
                close = Mock(side_effect=signals()[2])
                session.session.close = close
                self.assert_signal(primary, lambda: self.run_flow(
                    session, context_recorder=recorder, on_authenticated=Mock(side_effect=primary),
                ))
                close.assert_called_once()

    def test_primary_auth_failure_keeps_its_result_when_cleanup_raises_control(self):
        session, recorder = self.password_session(), Mock()
        session.routes[("POST", AUTH + "/api/accounts/password/verify")] = Response({"error": "incorrect password"}, status=401)
        recorder.finish_session.side_effect = signals()[0]
        session.session.close = Mock(side_effect=signals()[2])
        result = self.run_flow(session, context_recorder=recorder, allow_password_email_fallback=False)
        self.assertEqual("password_rejected", result["error"])
        session.session.close.assert_called_once()

    def test_wrapped_cache_control_escapes_original_object(self):
        for signal in signals():
            with self.subTest(signal=type(signal).__name__):
                wrapped = RuntimeError("private wrapper")
                wrapped.__cause__ = signal
                with patch.object(self.protocol.protocol_sessions, "load_session", side_effect=wrapped):
                    self.assert_signal(signal, lambda: self.protocol.refresh_access_token(EMAIL, account_id=7))

    def test_unrelated_caller_exception_does_not_hide_successful_cleanup_control(self):
        session, recorder = self.password_session(), Mock()
        signal = signals()[0]
        recorder.finish_session.side_effect = signal
        try:
            raise ValueError("handled by caller")
        except ValueError:
            self.assert_signal(signal, lambda: self.run_flow(session, context_recorder=recorder))
        self.assertTrue(session.closed)

    def test_same_caller_cancellation_object_remains_primary(self):
        from core.operations.runtime import OperationCancelled
        session, recorder = self.password_session(), Mock()
        primary = OperationCancelled("cancelled")
        recorder.finish_session.side_effect = signals()[0]
        try:
            raise primary
        except OperationCancelled:
            self.assert_signal(primary, lambda: self.run_flow(session, context_recorder=recorder,
                on_authenticated=Mock(side_effect=primary)))
        self.assertTrue(session.closed)

    def test_wrapped_malformed_cache_control_does_not_discard_or_login(self):
        signal = signals()[1]
        wrapped = ValueError("private cache wrapper")
        wrapped.__cause__ = signal
        self.load.return_value = self.cache()
        session = self.password_session()
        with patch.object(self.protocol, "BrowserSession", return_value=session), patch.object(
            self.protocol, "_restore_cookies", side_effect=wrapped,
        ), patch.object(self.protocol, "_network_preflight_with_retry") as preflight:
            self.assert_signal(signal, lambda: self.protocol.refresh_access_token(EMAIL, account_id=7))
        preflight.assert_not_called()
        self.protocol.protocol_sessions.invalidate_session.assert_not_called()
        self.assertTrue(session.closed)

    def test_fallback_primary_failure_survives_cleanup_control(self):
        from core.auth.protocol.openai_auth import AccountUnusableError, AuthorizeRouteRejectedError
        for primary in (AccountUnusableError("account_deactivated"), AuthorizeRouteRejectedError(403)):
            with self.subTest(primary=type(primary).__name__):
                original, fallback, recorder = self.password_session(), self.password_session(), Mock()
                rejected = self.protocol.ProtocolV2AuthError("password_rejected")
                recorder.finish_session.side_effect = [None, signals()[0]]
                with patch.object(self.protocol, "_network_preflight_with_retry", side_effect=[
                    (original, AUTH + "/authorize/start"), (fallback, AUTH + "/authorize/start"),
                ]), patch.object(self.protocol, "_authenticate", side_effect=[rejected, primary]):
                    result = self.protocol.refresh_access_token(EMAIL, account_id=7,
                        allow_password_email_fallback=True, context_recorder=recorder)
                self.assertEqual("account_deactivated" if isinstance(primary, AccountUnusableError)
                                 else "auth_route_rejected", result["error"])
                self.assertTrue(fallback.closed)
