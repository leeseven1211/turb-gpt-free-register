"""补密码独立登录按真实挑战完成邮箱和已有 MFA，不进入注册。"""
import json
import unittest
from contextlib import ExitStack
from http.cookiejar import CookieJar
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.accounts.password_setup import auth
from core.auth.state_machine import CancellationRequested
from core.email import mailbox_wait
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost

EMAIL = "password-auth@example.test"
AUTH = "https://auth.openai.com"
CHAT = "https://chatgpt.com"
CALLBACK = CHAT + "/api/auth/callback/openai"
INFO = {"accessToken": "fixture-at", "user": {"email": EMAIL, "id": "fixture-user"},
        "account": {"id": "fixture-account"}}


class Response:
    def __init__(self, payload=None, status=200, location=None, text=None):
        self.payload, self.status_code = payload, status
        self.headers = {"location": location} if location else {}
        self.text, self.url = text if text is not None else json.dumps(payload or {}), ""

    def json(self):
        return self.payload


class Session:
    def __init__(self, landing="/email-verification", routes=None):
        self.proxy = "fixture-route"
        self.session = SimpleNamespace(cookies=CookieJar(), close=Mock())
        self.calls = []
        self.routes = {
            ("GET", AUTH + "/authorize/start"): Response(status=302, location=AUTH + landing),
            ("GET", AUTH + landing): Response({}),
            ("GET", AUTH + "/api/accounts/email-otp/send"): Response({}),
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({"continue_url": CALLBACK}),
            ("GET", CALLBACK): Response({}),
            ("GET", CHAT + "/api/auth/session"): Response(INFO),
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({"continue_url": CALLBACK}),
        }
        self.routes.update(routes or {})

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if (method, url) not in self.routes:
            raise AssertionError(f"非预期请求：{method} {url}")
        response = self.routes[(method, url)]
        if isinstance(response, Exception):
            raise response
        response.url = url
        return response

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)

    def get_auth_headers(self, **kwargs):
        return {}

    get_auth_navigate_headers = get_auth_headers
    get_chatgpt_navigate_headers = get_auth_headers
    get_nextauth_headers = get_auth_headers


class PasswordSetupAuthCase(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.credentials = self.stack.enter_context(patch.object(auth, "get_account_login_credentials",
                                                                 return_value=("", "fixture-secret")))
        self.stack.enter_context(patch.object(auth.db, "get_account_by_email", return_value={"id": 7, "email": EMAIL,
            "user_id": "fixture-user", "chatgpt_account_id": "fixture-account"}))
        self.stack.enter_context(patch.object(auth.protocol_refresh, "account_email_is_invalid", return_value=False))
        self.wait = self.stack.enter_context(patch.object(auth.protocol_refresh, "wait_for_otp", return_value="123456"))
        self.totp = self.stack.enter_context(patch.object(auth.protocol_refresh, "_totp_code", return_value="654321"))
        self.preflight = self.stack.enter_context(patch.object(auth.login_steps, "_network_preflight_with_retry"))
        self.delegate = self.stack.enter_context(patch.object(auth.protocol_refresh, "refresh_access_token", return_value={"ok": True}))

    def run_flow(self, session, **kwargs):
        self.preflight.return_value = (session, AUTH + "/authorize/start")
        return auth.refresh_access_token(EMAIL, proxy="fixture-route", **kwargs)
