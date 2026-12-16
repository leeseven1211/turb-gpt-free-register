# -*- coding: utf-8 -*-
"""邮箱换绑重认证优先走密码入口；全部使用合成会话，不连接真实账号。"""
from __future__ import annotations

from contextlib import ExitStack
import unittest
from unittest.mock import patch


EMAIL = "original@example.test"
EMAIL_URL = "https://auth.openai.com/email-verification?state=fixture"
PASSWORD_URL = "https://auth.openai.com/log-in/password"
MFA_URL = "https://auth.openai.com/mfa-challenge/factor-fixture"
CALLBACK_URL = "https://chatgpt.com/api/auth/callback/openai"


class _Response:
    def __init__(self, url: str, text: str = "", status_code: int = 200):
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers = {"content-type": "text/html"}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _Session:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.visited = []

    def get_auth_navigate_headers(self, *, referer):
        return {"referer": referer}

    def get(self, url, **kwargs):
        self.visited.append(url)
        return next(self.responses)


class EmailChangeRecentLoginTests(unittest.TestCase):
    def setUp(self):
        from core.auth.protocol import auth_steps, login_steps

        self.login_steps = login_steps
        self.auth_steps = auth_steps
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.credentials = stack.enter_context(patch(
            "core.accounts.credentials.get_account_login_credentials",
            return_value=("fixture-password", "fixture-totp"),
        ))
        self.password = stack.enter_context(patch.object(
            auth_steps, "_password_verify", return_value={"continue_url": MFA_URL},
        ))
        self.mfa = stack.enter_context(patch.object(
            auth_steps, "_complete_mfa",
            return_value=({"accessToken": "fixture-fresh-at"}, "password_mfa_totp"),
        ))
        self.otp = stack.enter_context(patch.object(
            login_steps, "_validate_with_retry", return_value={"continue_url": CALLBACK_URL},
        ))
        stack.enter_context(patch.object(
            auth_steps, "_follow_and_fetch", return_value={"accessToken": "fixture-fresh-at"},
        ))

    def complete(self, session):
        return self.login_steps._complete_recent_login_on_session(
            session, EMAIL, EMAIL_URL, 123.0, email_source="email_butler",
        )

    def test_email_challenge_uses_offered_password_and_totp_without_old_mail(self):
        offered = PASSWORD_URL + "?state=fixture&mode=login"
        session = _Session([
            _Response(EMAIL_URL, '<a href="/log-in/password?state=fixture&amp;mode=login">使用密码</a>'),
            _Response(offered),
        ])

        result, auth_method = self.complete(session)

        self.assertEqual("fixture-fresh-at", result["accessToken"])
        self.assertEqual("password_mfa_totp", auth_method)
        self.assertEqual([EMAIL_URL, offered], session.visited)
        self.password.assert_called_once_with(session, "fixture-password")
        self.mfa.assert_called_once_with(
            session, {"continue_url": MFA_URL}, MFA_URL, "fixture-totp",
        )
        self.otp.assert_not_called()

    def test_email_challenge_can_use_standard_password_route(self):
        session = _Session([
            _Response(EMAIL_URL, "<p>请输入验证码</p>"),
            _Response(PASSWORD_URL),
        ])

        result, auth_method = self.complete(session)

        self.assertEqual("fixture-fresh-at", result["accessToken"])
        self.assertEqual("password_mfa_totp", auth_method)
        self.assertEqual([EMAIL_URL, PASSWORD_URL], session.visited)
        self.otp.assert_not_called()

    def test_unavailable_password_route_keeps_original_mailbox_challenge(self):
        for password_response in (
            _Response(PASSWORD_URL, status_code=404),
            _Response(EMAIL_URL),
        ):
            with self.subTest(status=password_response.status_code, url=password_response.url):
                self.otp.reset_mock()
                session = _Session([
                    _Response(EMAIL_URL, "<p>请输入验证码</p>"),
                    password_response,
                ])

                result, auth_method = self.complete(session)

                self.assertEqual("fixture-fresh-at", result["accessToken"])
                self.assertEqual("email_otp", auth_method)
                self.assertEqual([EMAIL_URL, PASSWORD_URL], session.visited)
                self.otp.assert_called_once_with(
                    session, EMAIL, 123.0, email_source="email_butler",
                )
        self.password.assert_not_called()

    def test_missing_password_keeps_email_login_without_password_navigation(self):
        self.credentials.return_value = ("", "")
        session = _Session([])

        result, auth_method = self.complete(session)

        self.assertEqual("fixture-fresh-at", result["accessToken"])
        self.assertEqual("email_otp", auth_method)
        self.assertEqual([], session.visited)
        self.password.assert_not_called()
        self.otp.assert_called_once_with(
            session, EMAIL, 123.0, email_source="email_butler",
        )

    def test_password_login_can_still_require_original_mailbox_challenge(self):
        self.password.return_value = {
            "continue_url": EMAIL_URL,
            "page": {"type": "email_verification"},
        }
        session = _Session([
            _Response(EMAIL_URL, '<a href="/log-in/password">使用密码</a>'),
            _Response(PASSWORD_URL),
        ])

        result, auth_method = self.complete(session)

        self.assertEqual("fixture-fresh-at", result["accessToken"])
        self.assertEqual("password_email_otp", auth_method)
        self.otp.assert_called_once_with(
            session, EMAIL, 123.0, email_source="email_butler",
        )
        self.mfa.assert_not_called()

    def test_untrusted_password_landing_never_submits_credentials(self):
        session = _Session([
            _Response(EMAIL_URL, '<a href="/log-in/password">使用密码</a>'),
            _Response("https://other.example/log-in/password"),
        ])

        with self.assertRaises(self.auth_steps.ProtocolV2AuthError) as caught:
            self.complete(session)

        self.assertEqual("password_login_unavailable", caught.exception.code)
        self.password.assert_not_called()
        self.mfa.assert_not_called()
        self.otp.assert_not_called()


class EmailChangeRecentLoginAdapterTests(unittest.TestCase):
    def test_reauth_forwards_same_session_to_unversioned_login(self):
        from core.accounts.email_change import reauth
        from core.auth.protocol import login_steps
        session, result = object(), {"protocol_session": object(), "access_token": "fixture-at"}
        with patch.object(login_steps, "perform_recent_login", return_value=result) as execute:
            received = reauth.perform_recent_login(session, EMAIL, email_source="email_butler", access_token="fixture-old-at")
        self.assertIs(result, received)
        execute.assert_called_once_with(session, EMAIL, email_source="email_butler", access_token="fixture-old-at")
