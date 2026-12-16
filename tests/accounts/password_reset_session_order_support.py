"""用真实 CookieJar 模拟旧登录事务 A 与新授权事务 B；不访问远端。"""
import json
from http.cookiejar import CookieJar
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse
from urllib.request import Request

from core.accounts.password_setup import reset
from core.auth.protocol import login_steps, session_state_steps
from tests.auth.protocol_session_initializer_support import EMAIL, ROUTE


AUTH = "https://auth.openai.com"


def cached_context():
    return {"cookies": [
        {"name": "auth-transaction", "value": "transaction-A", "domain": "auth.openai.com",
         "path": "/", "secure": True, "host_only": True},
        {"name": "__Secure-next-auth.session-token", "value": "synthetic-signed-in",
         "domain": "chatgpt.com", "path": "/", "secure": True, "host_only": True},
    ]}


def response(url, status=200, payload=None):
    data = payload or {}
    return SimpleNamespace(url=url, status_code=status, text=json.dumps(data), json=lambda: data)


class TransactionSession:
    def __init__(self):
        self.proxy = ROUTE
        self.session = SimpleNamespace(cookies=CookieJar(), close=Mock())
        self.events = []
        self.navigate_headers = []
        self.authorized_state = None

    def request_cookie(self, url):
        request = Request(url)
        self.session.cookies.add_cookie_header(request)
        return request.get_header("Cookie") or ""

    def transaction(self):
        return next((cookie.value for cookie in self.session.cookies if cookie.name == "auth-transaction"), None)

    def get_auth_navigate_headers(self, **kwargs):
        self.navigate_headers.append(dict(kwargs))
        return {}

    def get_auth_headers(self, **_kwargs):
        return {}

    def get(self, url, **_kwargs):
        parsed = urlparse(url)
        self.events.append(parsed.path)
        if parsed.path == "/authorize":
            self.authorized_state = parse_qs(parsed.query)["state"][0]
            landing = "/log-in/password" if self.transaction() == self.authorized_state else "/"
            return response(AUTH + landing)
        return response(url)

    def post(self, url, **_kwargs):
        assert url == reset._SEND_OTP
        self.events.append("send-otp")
        if self.transaction() != self.authorized_state:
            return response(url, 409, {"error": {"code": "invalid_state"}})
        return response(url)


def configure_transaction_preflight(monkeypatch, session):
    create = Mock(return_value=session)
    monkeypatch.setattr(login_steps, "BrowserSession", create)

    def warm(current):
        current.events.append(("warm", current.transaction()))

    def signin(current, _csrf, _email):
        current.events.append("signin-B")
        source = cached_context()
        # 新授权只生成本轮事务；不能在替身中补入已完成的登录会话。
        source["cookies"] = source["cookies"][:1]
        source["cookies"][0]["value"] = "transaction-B"
        session_state_steps._restore_cookies(current, source)
        return AUTH + "/authorize?state=transaction-B"

    monkeypatch.setattr(login_steps, "_warm_protocol_login_context", warm)
    monkeypatch.setattr(login_steps, "get_csrf_token", lambda _session: "synthetic-csrf")
    monkeypatch.setattr(login_steps, "human_delay", Mock())
    monkeypatch.setattr(login_steps, "probe_auth_session", Mock())
    monkeypatch.setattr(login_steps, "signin_openai", signin)
    return create


def reset_state(*, prime_login=False, snapshot=None, cached=None):
    return SimpleNamespace(
        entry=reset, email=EMAIL, account_id=7, account={"id": 7, "email": EMAIL},
        proxy=ROUTE, proxy_supplier=None, replay_snapshot=snapshot, refresh_before_reset=False,
        cached=cached if cached is not None else cached_context(), identity={"device_id": "synthetic-device"},
        prime_login=prime_login, checkpoint=Mock(), note=Mock(), session=None,
    )
