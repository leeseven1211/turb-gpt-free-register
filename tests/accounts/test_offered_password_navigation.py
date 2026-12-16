# -*- coding: utf-8 -*-
"""密码入口导航的共享原语，不连接真实账号或数据库。"""
from __future__ import annotations

import unittest
from unittest.mock import MagicMock

from core.auth.protocol import auth_steps as protocol_auth


OTP_URL = "https://auth.openai.com/email-verification"
PASSWORD_URL = "https://auth.openai.com/log-in/password"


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
    def __init__(self):
        self.proxy = ""
        self.session = MagicMock()
        self.get = MagicMock()

    def get_auth_headers(self, referer=""):
        return {"referer": referer}

    def get_auth_navigate_headers(self, referer="", **_kwargs):
        return {"referer": referer}


class OfferedPasswordLoginTests(unittest.TestCase):
    def test_uses_offered_same_origin_login_link_and_preserves_query(self):
        session = _Session()
        target = PASSWORD_URL + "?state=fixture&mode=login"
        session.get.side_effect = [
            _Response(OTP_URL, '<a href="/log-in/password?state=fixture&amp;mode=login">使用密码</a>'),
            _Response(target, '<input type="password">'),
        ]

        result = protocol_auth._open_offered_password_login(session, OTP_URL)

        self.assertEqual(target, result)
        self.assertEqual([OTP_URL, target], [call.args[0] for call in session.get.call_args_list])

    def test_normal_email_without_trusted_offer_keeps_current_email_challenge(self):
        for html in (
            '<p>请输入验证码</p>',
            '<a href="https://other.example/log-in/password">使用密码</a>',
            '<a href="https://auth.openai.com.other.example/log-in/password">使用密码</a>',
            '<a href="https://fixture@auth.openai.com/log-in/password">使用密码</a>',
            '<a href="/create-account/password">创建密码</a>',
            '<a href="javascript:location.href=\'/log-in/password\'">使用密码</a>',
        ):
            with self.subTest(html=html):
                session = _Session()
                session.get.return_value = _Response(OTP_URL, html)

                result = protocol_auth._open_offered_password_login(session, OTP_URL, allow_standard_route=False)

                self.assertEqual(OTP_URL, result)
                self.assertEqual([OTP_URL], [call.args[0] for call in session.get.call_args_list])

    def test_unoffered_or_untrusted_links_only_try_standard_login_route(self):
        for html in (
            '<p>请输入验证码</p>',
            '<a href="https://other.example/log-in/password">使用密码</a>',
            '<a href="https://auth.openai.com.other.example/log-in/password">使用密码</a>',
            '<a href="https://fixture@auth.openai.com/log-in/password">使用密码</a>',
            '<a href="/create-account/password">创建密码</a>',
            '<a href="javascript:location.href=\'/log-in/password\'">使用密码</a>',
        ):
            for final_url in (PASSWORD_URL, OTP_URL):
                with self.subTest(html=html, final_url=final_url):
                    session = _Session()
                    session.get.side_effect = [_Response(OTP_URL, html), _Response(final_url)]
                    if final_url == PASSWORD_URL:
                        self.assertEqual(PASSWORD_URL, protocol_auth._open_offered_password_login(session, OTP_URL))
                    else:
                        with self.assertRaises(protocol_auth.ProtocolAuthError) as caught:
                            protocol_auth._open_offered_password_login(session, OTP_URL)
                        self.assertEqual("password_login_unavailable", caught.exception.code)
                        self.assertIs(caught.exception.mutation_submitted, False)
                        self.assertIs(caught.exception.action_dispatched, False)
                        self.assertFalse(caught.exception.reconcile_required)
                    self.assertEqual([OTP_URL, PASSWORD_URL], [call.args[0] for call in session.get.call_args_list])

    def test_password_link_must_finish_on_trusted_login_page(self):
        for final_url in ("https://other.example/log-in/password", "https://auth.openai.com/create-account/password"):
            with self.subTest(final_url=final_url):
                session = _Session()
                session.get.side_effect = [
                    _Response(OTP_URL, '<a href="/log-in/password">使用密码</a>'),
                    _Response(final_url),
                ]
                with self.assertRaises(protocol_auth.ProtocolAuthError) as caught:
                    protocol_auth._open_offered_password_login(session, OTP_URL)
                self.assertEqual("password_login_unavailable", caught.exception.code)

    def test_navigation_failures_report_no_password_submission_and_allow_browser_fallback(self):
        for stage in ("otp_page", "password_page"):
            for failure in ("timeout", "http_error"):
                with self.subTest(stage=stage, failure=failure):
                    session = _Session()
                    initial = _Response(OTP_URL, '<a href="/log-in/password">使用密码</a>')
                    failed = (
                        TimeoutError("fixture-private-navigation-detail")
                        if failure == "timeout" else _Response(
                            OTP_URL if stage == "otp_page" else PASSWORD_URL, status_code=503,
                        )
                    )
                    session.get.side_effect = [failed] if stage == "otp_page" else [initial, failed]

                    with self.assertRaises(protocol_auth.ProtocolAuthError) as caught:
                        protocol_auth._open_offered_password_login(session, OTP_URL)

                    error = caught.exception
                    self.assertEqual("password_login_unavailable", error.code)
                    self.assertIs(error.mutation_submitted, False)
                    self.assertIs(error.action_dispatched, False)
                    self.assertFalse(error.reconcile_required)
                    self.assertTrue(error.roxy_fallback_allowed)
                    self.assertNotIn("fixture-private-navigation-detail", str(error))


    def test_optional_standard_route_only_falls_back_for_trusted_404(self):
        for failure, expected_code in (
            (_Response(PASSWORD_URL, status_code=404), None),
            (_Response(PASSWORD_URL, status_code=503), "password_login_unavailable"),
            (TimeoutError("fixture-private-navigation-detail"), "password_login_unavailable"),
        ):
            with self.subTest(failure=type(failure).__name__, expected_code=expected_code):
                session = _Session()
                session.get.side_effect = [_Response(OTP_URL), failure]
                if expected_code is None:
                    result = protocol_auth._open_offered_password_login(
                        session, OTP_URL, require_standard_route=False,
                    )
                    self.assertEqual(OTP_URL, result)
                else:
                    with self.assertRaises(protocol_auth.ProtocolAuthError) as caught:
                        protocol_auth._open_offered_password_login(
                            session, OTP_URL, require_standard_route=False,
                        )
                    self.assertEqual(expected_code, caught.exception.code)
                    self.assertIs(caught.exception.mutation_submitted, False)
                    self.assertIs(caught.exception.action_dispatched, False)
                self.assertEqual(
                    [OTP_URL, PASSWORD_URL],
                    [call.args[0] for call in session.get.call_args_list],
                )
