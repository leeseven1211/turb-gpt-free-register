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


class _Response:
    def __init__(self, payload=None, status=200, location=None):
        self.payload = payload
        self.status_code = status
        self.headers = {"location": location} if location else {}
        self.text = "{}"
        self.url = ""

    def json(self):
        return self.payload


class _Session:
    def __init__(self, routes=None):
        self.proxy = ""
        self.device_id = "device-1"
        self.browser_profile = {
            "screen_width": 1920,
            "screen_height": 1080,
            "device_pixel_ratio": 1,
            "hardware_concurrency": 8,
            "device_memory": 8,
            "js_heap_size_limit": 4096000000,
        }
        self.session = SimpleNamespace(cookies=RequestsCookieJar(), close=self.close)
        self.session.cookies.set(
            "__Secure-next-auth.session-token",
            "cookie-1",
            domain="chatgpt.com",
            path="/",
        )
        self.routes = {
            ("GET", CHAT + "/api/auth/session"): _Response(SESSION_INFO),
            ("GET", AUTH + "/authorize/start"): _Response(
                status=302, location=AUTH + "/log-in/password"
            ),
            ("GET", AUTH + "/log-in/password"): _Response({}),
            ("POST", AUTH + "/api/accounts/password/verify"): _Response(
                {"continue_url": CHAT + "/api/auth/callback/openai"}
            ),
            ("GET", CHAT + "/api/auth/callback/openai"): _Response({}),
        }
        self.routes.update(routes or {})
        self.calls = []
        self.closed = False

    def close(self):
        self.closed = True

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        response = self.routes.get((method, url))
        if response is None:
            raise AssertionError(f"意外请求：{method} {url}")
        if isinstance(response, BaseException):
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


