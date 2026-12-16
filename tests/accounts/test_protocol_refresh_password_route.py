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


class ProtocolRefreshPasswordRouteTests(ProtocolRefreshTestCase):
    def test_invalid_email_can_use_server_offered_password_route(self):
        self.stack.enter_context(patch.object(self.protocol, "account_email_is_invalid", return_value=True))
        session = Session(landing="/email-verification", routes={
            ("GET", AUTH + "/email-verification"): Response({}),
            ("GET", AUTH + "/log-in/password"): Response({}),
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        self.assertTrue(self.run_flow(session)["ok"])

    def test_normal_email_with_saved_password_probes_password_before_otp(self):
        session = Session(landing="/email-verification", routes={
            ("GET", AUTH + "/email-verification"): Response({}),
            ("GET", AUTH + "/log-in/password"): Response({}),
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        result = self.run_flow(session)
        self.assertTrue(result["ok"], result)
        self.assertEqual("password", result["auth_method"])
        self.assertEqual(["/api/accounts/password/verify"],
                         [url.removeprefix(AUTH) for method, url, _ in session.calls if method == "POST"])

    def test_normal_email_password_probe_returning_email_otp_continues_with_otp(self):
        session = Session(landing="/email-verification", routes={
            ("GET", AUTH + "/email-verification"): Response({}),
            ("GET", AUTH + "/log-in/password"): Response(status=302, location=AUTH + "/email-verification"),
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        result = self.run_flow(session)
        self.assertTrue(result["ok"], result)
        self.assertEqual("email_otp", result["auth_method"])
        self.assertEqual(["/api/accounts/email-otp/validate"],
                         [url.removeprefix(AUTH) for method, url, _ in session.calls if method == "POST"])

    def test_normal_email_password_probe_network_failure_does_not_start_otp(self):
        session = Session(landing="/email-verification", routes={
            ("GET", AUTH + "/email-verification"): Response({}),
            ("GET", AUTH + "/log-in/password"): Response(status=503),
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })

        result = self.run_flow(session)

        self.assertEqual("auth_navigation_failed", result["error"])
        self.assertFalse(any(url.endswith("/api/accounts/email-otp/validate")
                             for method, url, _ in session.calls if method == "POST"))

    def test_email_otp_without_saved_password_does_not_probe_or_submit_password(self):
        self.stack.enter_context(patch.object(self.protocol, "get_account_login_credentials", return_value=("", "JBSWY3DPEHPK3PXP")))
        session = Session(landing="/email-verification", routes={
            ("GET", AUTH + "/email-verification"): Response({}),
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        result = self.run_flow(session)
        self.assertTrue(result["ok"], result)
        self.assertEqual("email_otp", result["auth_method"])
        self.assertFalse(any(url.endswith("/api/accounts/password/verify") for method, url, _ in session.calls if method == "POST"))
