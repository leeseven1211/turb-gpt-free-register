"""Team 复用账号登录时的身份、恢复和个人会话隔离回归。"""
from __future__ import annotations

import base64
import json
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.teams.auth import TeamAuthenticator

_LOAD_CONTEXT = TeamAuthenticator._load_context


def token(*, email="member@example.test", user="user-member", workspace="personal", expired=False):
    payload = {
        "exp": 1 if expired else 4_102_444_800,
        "https://api.openai.com/profile": {"email": email},
        "https://api.openai.com/auth": {
            "chatgpt_user_id": user, "chatgpt_account_id": workspace,
        },
    }
    encode = lambda value: base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")
    return encode({"alg": "none"}) + "." + encode(payload) + ".test"


def session_info(access_token=None, *, email="member@example.test", user="user-member", workspace="personal"):
    return {
        "user": {"id": user, "email": email}, "account": {"id": workspace},
        "accessToken": access_token or token(email=email, user=user, workspace=workspace),
        "sessionToken": "测试私有Cookie",
    }


class HttpSession:
    def __init__(self, responses=()):
        self.responses = list(responses)
        self.session = SimpleNamespace(cookies=Mock(), close=Mock())
        self.proxy = "http://proxy.invalid"
        self.requests = []

    def get_chatgpt_headers(self, **_kwargs):
        return {}

    def get_nextauth_headers(self, **_kwargs):
        return {}

    def get_auth_headers(self, **_kwargs):
        return {}

    def get(self, url, **kwargs):
        self.requests.append((url, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        return response


def response(data, status=200):
    return SimpleNamespace(status_code=status, json=lambda: data)


class AuthRecoveryFixture(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.account = {"id": 7, "email": "member@example.test", "user_id": "user-member"}
        self.route = SimpleNamespace(proxy_url="http://proxy.invalid", release=Mock())
        self.sessions = []
        self.stack.enter_context(patch("core.storage.accounts.get_account", return_value=self.account))
        self.saved = self.stack.enter_context(
            patch("core.storage.accounts.get_account_chatgpt_session", return_value=None))
        self.stack.enter_context(
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=self.route))
        self.stack.enter_context(
            patch.object(TeamAuthenticator, "_load_context", return_value={}))
        self.stack.enter_context(
            patch("core.storage.accounts.protocol_sessions.load_session", return_value=None))
        self.credentials = self.stack.enter_context(
            patch("core.accounts.credentials.get_account_login_credentials", return_value=("测试密码", "测试TOTP")))
        self.preflight = self.stack.enter_context(
            patch("core.accounts.liveness.protocol.v3._network_preflight_with_retry"))
        from core.accounts.liveness.protocol import v3
        self.original_authenticate = v3._authenticate
        self.authenticate = self.stack.enter_context(
            patch("core.accounts.liveness.protocol.v3._authenticate"))
        self.cache_save = self.stack.enter_context(
            patch("core.storage.accounts.protocol_sessions.save_session",
                  side_effect=AssertionError("不得覆盖个人会话")))
        self.account_save = self.stack.enter_context(
            patch("core.storage.accounts.update_account_liveness",
                  side_effect=AssertionError("不得覆盖账号个人凭据")))
        self.stack.enter_context(
            patch("core.storage.accounts.device_profiles.remember_session",
                  side_effect=AssertionError("不得写个人设备会话")))
        self.stack.enter_context(
            patch("core.auth.protocol.session.BrowserSession", side_effect=self.browser))

    def browser(self, **_kwargs):
        session = self.sessions.pop(0)
        return session

    def login_boundary(self, info=None):
        fresh = HttpSession([response({"accounts": {}})])
        self.preflight.return_value = fresh, "https://auth.openai.com/log-in/password"
        self.authenticate.return_value = info or session_info(), ["password", "email_otp", "mfa"]
        return fresh
