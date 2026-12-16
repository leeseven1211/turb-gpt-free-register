# -*- coding: utf-8 -*-
"""统一协议刷新的离线 HTTP、邮箱与私有仓储替身。"""
import json
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from requests.cookies import RequestsCookieJar


EMAIL = "protocol@example.test"
AUTH = "https://auth.openai.com"
CHAT = "https://chatgpt.com"
SESSION = {"accessToken": "fixture-at", "user": {"email": EMAIL, "id": "u-1"},
           "account": {"id": "a-1", "planType": "free"}}


class Response:
    def __init__(self, payload=None, status=200, location=None):
        self.payload = payload
        self.status_code = status
        self.headers = {"location": location} if location else {}
        self.text = json.dumps(payload or {})
        self.url = ""

    def json(self):
        return self.payload


class Session:
    def __init__(self, landing="/log-in/password", routes=None, **kwargs):
        self.proxy = kwargs.get("proxy", "")
        self.device_id = "fixture-device"
        self.browser_profile = {"screen_width": 1920, "screen_height": 1080,
                                "device_pixel_ratio": 1, "hardware_concurrency": 8,
                                "device_memory": 8, "js_heap_size_limit": 4096000000}
        self.session = SimpleNamespace(cookies=RequestsCookieJar(), close=self.close)
        self.session.cookies.set("__Secure-next-auth.session-token", "fixture-cookie", domain="chatgpt.com", path="/")
        self.routes = {("GET", AUTH + "/authorize/start"): Response(status=302, location=AUTH + landing),
                       ("GET", AUTH + landing): Response({}),
                       ("GET", CHAT + "/api/auth/session"): Response(SESSION),
                       ("GET", CHAT + "/api/auth/callback/openai"): Response({})}
        self.routes.update(routes or {})
        self.calls = []
        self.observed = []
        self.closed = False

    def observe_url(self, url, *, source="document"):
        self.observed.append((url, source))
        return True

    def close(self):
        self.closed = True

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        value = self.routes.get((method, url))
        if value is None:
            raise AssertionError(f"Unexpected fixture request: {method} {url}")
        if isinstance(value, Exception):
            raise value
        value.url = url
        return value

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)

    def get_auth_headers(self, **kwargs):
        return {}

    get_auth_navigate_headers = get_auth_headers
    get_chatgpt_navigate_headers = get_auth_headers
    get_nextauth_headers = get_auth_headers


class ProtocolRefreshTestCase(unittest.TestCase):
    def setUp(self):
        from core.accounts.liveness.protocol import refresh
        from core.auth.protocol import auth_steps

        self.protocol = refresh
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.target = {"id": 7, "email": EMAIL, "user_id": "u-1", "chatgpt_account_id": "a-1"}
        for name in ("get_account", "get_account_by_email"):
            self.stack.enter_context(patch.object(refresh.db, name, return_value=self.target))
        self.stack.enter_context(patch.object(refresh, "get_account_login_credentials", return_value=("fixture-password", "JBSWY3DPEHPK3PXP")))
        self.stack.enter_context(patch.object(refresh, "account_email_is_invalid", return_value=False))
        self.stack.enter_context(patch.object(auth_steps, "request_sentinel_token", return_value={}))
        self.stack.enter_context(patch.object(auth_steps, "build_sentinel_header", return_value=("fixture", None)))
        self.stack.enter_context(patch.object(refresh, "_totp_code", return_value="123456"))
        self.stack.enter_context(patch.object(refresh, "wait_for_otp", return_value="654321"))
        self.stack.enter_context(patch.object(refresh, "send_email_otp"))
        self.load = self.stack.enter_context(patch.object(refresh.protocol_sessions, "load_session", return_value=None))
        self.save = self.stack.enter_context(patch.object(refresh.protocol_sessions, "save_session"))
        self.stack.enter_context(patch.object(refresh.protocol_sessions, "invalidate_session"))
        self.stack.enter_context(patch.object(refresh.device_profiles, "remember_session"))

    def run_flow(self, session, **kwargs):
        with patch.object(self.protocol, "_network_preflight_with_retry", return_value=(session, AUTH + "/authorize/start")):
            return self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="", **kwargs)

    def cache(self):
        return {"cookies": [{"name": "__Secure-next-auth.session-token", "value": "fixture-cached", "domain": "chatgpt.com", "path": "/", "secure": True}],
                "device_id": "fixture-device", "browser_profile": Session().browser_profile,
                "user_id": "u-1", "chatgpt_account_id": "a-1"}
