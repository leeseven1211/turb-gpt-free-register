# -*- coding: utf-8 -*-
"""改密专用刷新认证结果捕获契约测试。"""
from __future__ import annotations

from contextlib import ExitStack
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from requests.cookies import RequestsCookieJar


EMAIL = "capture@example.test"
AUTH = "https://auth.openai.com"
CHAT = "https://chatgpt.com"
SESSION_INFO = {
    "accessToken": "fixture-at",
    "user": {"email": EMAIL, "id": "user-1"},
    "account": {"id": "account-1"},
}


from tests.accounts._password_reset_capture_support import _Session


class ProtocolRefreshCaptureTests(TestCase):
    def setUp(self):
        from core.accounts.liveness.protocol import refresh
        from core.auth.protocol import auth_steps

        self.protocol = refresh
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.target = {
            "id": 7,
            "email": EMAIL,
            "user_id": "user-1",
            "chatgpt_account_id": "account-1",
        }
        for name in ("get_account", "get_account_by_email"):
            self.stack.enter_context(patch.object(refresh.db, name, return_value=self.target))
        self.stack.enter_context(
            patch.object(
                refresh,
                "get_account_login_credentials",
                return_value=("fixture-password", ""),
            )
        )
        self.stack.enter_context(patch.object(refresh, "account_email_is_invalid", return_value=False))
        self.stack.enter_context(patch.object(auth_steps, "request_sentinel_token", return_value={}))
        self.stack.enter_context(patch.object(auth_steps, "build_sentinel_header", return_value=("fixture", None)))
        self.stack.enter_context(patch.object(refresh, "send_email_otp"))
        self.stack.enter_context(patch.object(refresh, "wait_for_otp", return_value="654321"))
        self.load = self.stack.enter_context(
            patch.object(refresh.protocol_sessions, "load_session", return_value=None)
        )
        self.save = self.stack.enter_context(patch.object(refresh.protocol_sessions, "save_session"))
        self.remember = self.stack.enter_context(
            patch.object(refresh.device_profiles, "remember_session")
        )

    def _run(self, session, **kwargs):
        with patch.object(
            self.protocol,
            "_network_preflight_with_retry",
            return_value=(session, AUTH + "/authorize/start"),
        ):
            return self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="", **kwargs)

    def _cache(self):
        return {
            "cookies": [
                {
                    "name": "__Secure-next-auth.session-token",
                    "value": "cached-cookie",
                    "domain": "chatgpt.com",
                    "path": "/",
                }
            ],
            "device_id": "device-1",
            "browser_profile": _Session().browser_profile,
            "user_id": "user-1",
            "chatgpt_account_id": "account-1",
        }

    def test_protocol_opt_out_captures_fresh_session_without_private_store_side_effects(self):
        result = self._run(_Session(), persist_session=False, reuse_session=False)

        self.assertTrue(result["ok"], result)
        self.assertIn("_protocol_session", result)
        self.assertNotIn("_protocol_session", result["auth"])
        captured = result["_protocol_session"]
        self.assertEqual("device-1", captured["device_id"])
        self.assertEqual("user-1", captured["user_id"])
        self.assertEqual("account-1", captured["chatgpt_account_id"])
        self.assertEqual("cookie-1", captured["cookies"][0]["value"])
        self.save.assert_not_called()
        self.remember.assert_not_called()

    def test_protocol_opt_out_does_not_load_old_cookie_session(self):
        self.load.return_value = self._cache()
        result = self._run(_Session(), persist_session=False, reuse_session=False)

        self.assertTrue(result["ok"], result)
        self.assertEqual("password", result["auth_method"])
        self.load.assert_not_called()
        self.save.assert_not_called()
        self.remember.assert_not_called()

    def test_protocol_can_reuse_valid_cached_session_without_persisting_it(self):
        self.load.return_value = self._cache()
        cached = _Session()
        with patch.object(self.protocol, "BrowserSession", return_value=cached):
            result = self.protocol.refresh_access_token(
                EMAIL,
                account_id=7,
                proxy="",
                persist_session=False,
                reuse_session=True,
            )

        self.assertTrue(result["ok"], result)
        self.assertEqual("session_cookie", result["auth_method"])
        self.assertIn("_protocol_session", result)
        self.assertNotIn("_protocol_session", result["auth"])
        self.save.assert_not_called()
        self.remember.assert_not_called()
