"""AT 作用域内的预检、OTP 与 OAuth 回调重试。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import requests

from core.network.at_transport_recovery import (
    AtRecoveryScope, AtRecoveryTimeout, exhausted, recover_request,
)
from tests.accounts._at_transport_support import URL, response


class AtExistingRetryIntegrationCases:
    def test_shared_authorize_retry_budget_is_only_replaced_inside_at_scope(self):
        from core.auth.protocol import openai_auth

        with patch.object(openai_auth._protocol_cfg, "OPENAI_PROXY_RETRY_MAX_ATTEMPTS", 3):
            self.assertEqual(3, openai_auth._proxy_retry_config()[0])
            with AtRecoveryScope().activate():
                self.assertEqual((1, 0.0), openai_auth._proxy_retry_config())
            self.assertEqual(3, openai_auth._proxy_retry_config()[0])

    def test_preflight_does_not_add_another_route_loop_in_at_scope(self):
        from core.auth.protocol import login_steps

        session = SimpleNamespace(session=SimpleNamespace(close=Mock()), proxy="fixture")
        supplier = Mock(return_value="fixture")
        with (
            patch.object(login_steps, "BrowserSession", return_value=session),
            patch.object(login_steps, "_warm_protocol_login_context", side_effect=requests.ConnectionError("connection")),
            AtRecoveryScope().activate(), self.assertRaises(requests.ConnectionError),
        ):
            login_steps._network_preflight_with_retry("fixture@example.test", "fixture", proxy_supplier=supplier)
        supplier.assert_called_once_with(1)

    def test_exhausted_otp_request_does_not_resend_and_restart_the_step(self):
        from core.auth.protocol import login_steps

        error = requests.ConnectionError("connection closed")
        scope = AtRecoveryScope()
        with scope.activate():
            with self.assertRaises(requests.ConnectionError):
                recover_request(SimpleNamespace(), "POST", URL, Mock(side_effect=error))
            with (
                patch.object(login_steps, "_ensure_at_otp_sent", return_value=1),
                patch.object(login_steps, "wait_for_otp", return_value="654321"),
                patch.object(login_steps, "validate_email_otp", side_effect=error),
                patch.object(login_steps, "_resend_at_otp") as send,
                self.assertRaises(requests.ConnectionError),
            ):
                login_steps._validate_with_retry(object(), "fixture@example.test", 1)
            send.assert_not_called()

    def test_oauth_callback_is_not_replayed_by_the_low_level_request_wrapper(self):
        error = requests.ConnectionError("connection closed")
        invoke = Mock(side_effect=error)
        with AtRecoveryScope().activate():
            with self.assertRaises(requests.ConnectionError):
                recover_request(SimpleNamespace(), "GET", "https://chatgpt.com/api/auth/callback/openai?code=private", invoke)
            self.assertFalse(exhausted(error))
        invoke.assert_called_once()

    def test_callback_probes_session_then_has_only_one_original_route_recovery(self):
        from core.accounts.liveness.protocol import callback

        callback_url = "https://chatgpt.com/api/auth/callback/openai?code=private"
        info = {"accessToken": "fixture"}
        callback_response = response(302)
        callback_response.headers["Location"] = "/"
        replies = iter([requests.ConnectionError("connection closed"), response(401), callback_response, response(200)])
        requests_seen = []
        session = SimpleNamespace(session=SimpleNamespace(cookies=[]), blocked_until=0,
                                  get_nextauth_headers=lambda **_kwargs: {}, get_chatgpt_navigate_headers=lambda **_kwargs: {})

        def invoke(url, **_kwargs):
            requests_seen.append(url)
            reply = next(replies)
            if isinstance(reply, BaseException):
                raise reply
            return reply

        session.get = lambda url, **kwargs: recover_request(session, "GET", url, lambda: invoke(url, **kwargs))
        scope = AtRecoveryScope()
        with scope.activate(), patch.object(callback, "_verify_session", return_value=info):
            self.assertIs(info, callback.complete_callback(session, callback_url, referer="fixture", email="fixture@example.test"))
        self.assertEqual([callback_url, callback._SESSION_URL, callback_url, callback._SESSION_URL], requests_seen)
        self.assertEqual(1, scope.same_route_retries)

    def test_callback_session_does_not_repeat_an_already_exhausted_http_request(self):
        from core.accounts.liveness.protocol import callback

        invoke = Mock(side_effect=[response(503), response(503)])
        session = SimpleNamespace(get_nextauth_headers=lambda **_kwargs: {})
        session.get = lambda url, **_kwargs: recover_request(session, "GET", url, invoke)
        with AtRecoveryScope().activate(), self.assertRaises(callback.CallbackRecoveryError):
            callback._read_session(session, "fixture@example.test", recovery=callback._Recovery(), hop=1, checkpoint=None)
        self.assertEqual(2, invoke.call_count)

    def test_active_callback_uses_the_at_network_statuses_without_changing_legacy_policy(self):
        from core.accounts.liveness.protocol import callback

        url = "https://chatgpt.com/api/auth/callback/openai?code=private"
        for status in (408, 500, 520, 521, 522, 523, 524):
            with self.subTest(status=status):
                failed = response(status)
                args = {"kind": "http_error", "hop": 1, "attempt": 0, "response": failed}
                self.assertFalse(callback._failure("oauth_callback_failed", "oauth_callback", url, **args).retryable)
                with AtRecoveryScope().activate():
                    self.assertTrue(callback._failure("oauth_callback_failed", "oauth_callback", url, **args).retryable)

    def test_callback_deadline_signal_escapes_without_probe_or_replay(self):
        from core.accounts.liveness.protocol import callback

        session = SimpleNamespace(get=Mock(side_effect=AtRecoveryTimeout("fixture-deadline")),
                                  get_nextauth_headers=lambda **_kwargs: {}, get_chatgpt_navigate_headers=lambda **_kwargs: {})
        with AtRecoveryScope().activate(), self.assertRaises(AtRecoveryTimeout):
            callback.complete_callback(session, "https://chatgpt.com/api/auth/callback/openai?code=private",
                                       referer="fixture", email="fixture@example.test")
        session.get.assert_called_once()

    def test_callback_with_existing_cookie_probes_without_replaying_the_code(self):
        from core.accounts.liveness.protocol import callback

        cookie = SimpleNamespace(name="__Secure-next-auth.session-token", domain="chatgpt.com", value="fixture")
        seen = []
        replies = iter([requests.ConnectionError("connection closed"), response(401)])
        session = SimpleNamespace(session=SimpleNamespace(cookies=[cookie]), blocked_until=0,
                                  get_nextauth_headers=lambda **_kwargs: {}, get_chatgpt_navigate_headers=lambda **_kwargs: {})

        def invoke(url):
            seen.append(url)
            reply = next(replies)
            if isinstance(reply, BaseException):
                raise reply
            return reply

        session.get = lambda url, **_kwargs: recover_request(session, "GET", url, lambda: invoke(url))
        url = "https://chatgpt.com/api/auth/callback/openai?code=private"
        with AtRecoveryScope().activate(), self.assertRaises(callback.CallbackRecoveryError):
            callback.complete_callback(session, url, referer="fixture", email="fixture@example.test")
        self.assertEqual([url, callback._SESSION_URL], seen)

