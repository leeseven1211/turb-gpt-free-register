"""P2 #3/#4 专项回归：host-only Cookie 作用域保留与 Roxy oai-did 目标服务域严格校验证据。"""
from __future__ import annotations

from http.cookiejar import Cookie, CookieJar, DefaultCookiePolicy
import os
from types import SimpleNamespace
from unittest.mock import patch
from urllib.request import Request

from cryptography.fernet import Fernet

from core.auth.protocol.session import BrowserSession
from core.network.wreq_transport import WreqCookies
from core.registration._session_cookie_sync import apply_oai_did_cookies
from core.registration.device_profile_capture import (
    _copy_transport_cookies,
    sync_postprocess_session,
)
from core.registration.roxy_device_profile import (
    capture_roxy_device_profile,
    persist_roxy_registration_device_profile,
)
from core.storage.accounts import device_profiles
from tests.registration.registration_capture_payload import _native_registration_snapshot
from tests.storage_support import account_record_access, team_registration_records
from tests.support_pg import PostgresTestCase


def _host_only_cookie(name: str, value: str, *, domain: str = "chatgpt.com", secure: bool = True, expires: int | None = 1893456000) -> Cookie:
    return Cookie(
        version=0, name=name, value=value, port=None, port_specified=False,
        domain=domain, domain_specified=False, domain_initial_dot=False,
        path="/", path_specified=True,
        secure=secure, expires=expires, discard=(expires is None),
        comment=None, comment_url=None, rest={}, rfc2109=False,
    )


def _domain_cookie(name: str, value: str, *, domain: str = ".chatgpt.com", secure: bool = True, expires: int | None = 1893456000) -> Cookie:
    return Cookie(
        version=0, name=name, value=value, port=None, port_specified=False,
        domain=domain, domain_specified=True, domain_initial_dot=domain.startswith("."),
        path="/", path_specified=True,
        secure=secure, expires=expires, discard=(expires is None),
        comment=None, comment_url=None, rest={}, rfc2109=False,
    )


def _full_roxy_facts() -> dict:
    return {
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
        "navigator_platform": "Win32",
        "screen_width": 1920,
        "screen_height": 1080,
        "device_pixel_ratio": 1.0,
        "hardware_concurrency": 8,
        "device_memory": 8,
        "js_heap_size_limit": 4294967296,
    }


def test_cookie_migration_and_oai_did_preserve_host_only_scope():
    # 1) 纯 CookieJar / WreqCookies 离线核验 host-only 与 domain cookie 作用域差异
    old_cookies = WreqCookies()
    old_cookies.jar.set_cookie(_host_only_cookie("host_secret", "hv1", domain="chatgpt.com", secure=True, expires=1893456000))
    old_cookies.jar.set_cookie(_domain_cookie("dom_secret", "dv1", domain=".chatgpt.com", secure=True, expires=1893456000))
    old_cookies.jar.set_cookie(_host_only_cookie("oai-did", "old-did", domain="chatgpt.com", secure=True, expires=1893456111))

    new_cookies = WreqCookies()
    old_t = SimpleNamespace(cookies=old_cookies)
    new_t = SimpleNamespace(cookies=new_cookies)
    _copy_transport_cookies(old_t, new_t)

    copied = {c.name: c for c in new_cookies.jar}
    assert copied["host_secret"].domain == "chatgpt.com"
    assert copied["host_secret"].domain_specified is False
    assert copied["host_secret"].domain_initial_dot is False
    assert copied["host_secret"].secure is True and copied["host_secret"].expires == 1893456000
    assert copied["dom_secret"].domain == ".chatgpt.com"
    assert copied["dom_secret"].domain_specified is True and copied["dom_secret"].domain_initial_dot is True

    # 用标准 CookieJar 策略按请求构造 Cookie 请求头：子域绝不能收到 host_secret，HTTP 不能收到 secure=True
    policy = DefaultCookiePolicy(strict_ns_domain=DefaultCookiePolicy.DomainStrictNonDomain)
    check_jar = CookieJar(policy=policy)
    for c in new_cookies.jar:
        check_jar.set_cookie(c)

    req_sub_https = Request("https://sub.chatgpt.com/backend-api")
    check_jar.add_cookie_header(req_sub_https)
    sub_header = req_sub_https.get_header("Cookie") or ""
    assert "host_secret=" not in sub_header
    assert "dom_secret=dv1" in sub_header

    req_root_https = Request("https://chatgpt.com/backend-api")
    check_jar.add_cookie_header(req_root_https)
    root_header = req_root_https.get_header("Cookie") or ""
    assert "host_secret=hv1" in root_header and "dom_secret=dv1" in root_header

    req_root_http = Request("http://chatgpt.com/backend-api")
    check_jar.add_cookie_header(req_root_http)
    assert not req_root_http.has_header("Cookie")

    # apply_oai_did_cookies 原地更新 host-only oai-did 时不得扩大成域 Cookie 或丢失 secure/expires
    apply_oai_did_cookies(new_cookies, "new-did")
    updated_did = next(c for c in new_cookies.jar if c.name == "oai-did" and c.domain == "chatgpt.com")
    assert updated_did.value == "new-did"
    assert updated_did.domain_specified is False
    assert updated_did.domain_initial_dot is False
    assert updated_did.secure is True and updated_did.expires == 1893456111

    # 2) 真实 BrowserSession / sync_postprocess_session 切档迁移同样保留 host-only
    session = BrowserSession(proxy="", detect_exit_geo=False)
    try:
        session.session.cookies.jar.set_cookie(
            _host_only_cookie("__Host-session", "h-tok", domain="auth.openai.com", secure=True, expires=1893456222),
        )
        assert sync_postprocess_session(session, _native_registration_snapshot()) is True
        migrated = next(c for c in session.session.cookies.jar if c.name == "__Host-session")
        assert migrated.domain == "auth.openai.com"
        assert migrated.domain_specified is False
        assert migrated.domain_initial_dot is False
        assert migrated.secure is True and migrated.expires == 1893456222
    finally:
        session.close()


class RoxyTrustedCookieDomainTests(PostgresTestCase):
    def setUp(self):
        self.key_patch = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        self.key_patch.start()
        self.addCleanup(self.key_patch.stop)
        account_record_access.initialize_record_schema()

    def test_roxy_rejects_untrusted_domain_oai_did_and_prefers_trusted_domain(self):
        email = "roxy-domain@example.test"
        aid = int(team_registration_records.create_account({"email": email}))
        opened = SimpleNamespace(
            profile_id="rp-dom",
            raw={"data": {}},
            device_capture_snapshot={"capture_kind": "registration", "operation": "registration"},
        )
        facts = _full_roxy_facts()

        for untrusted in (
            [{"name": "oai-did", "value": "foreign-did", "domain": "example.invalid"}],
            [{"name": "oai-did", "value": "lookalike-did", "domain": "chatgpt.com.evil.test"}],
            [{"name": "oai-did", "value": "nodomain-did"}],
            [{"name": "oai-did", "value": "empty-domain-did", "domain": ""}],
        ):
            with self.subTest(untrusted=untrusted):
                drv = SimpleNamespace(get_cookies=lambda c=untrusted: c, execute_script=lambda _s: facts)
                assert capture_roxy_device_profile(drv, opened) is None
                assert persist_roxy_registration_device_profile(aid, email, drv, opened) is False
                assert getattr(opened, "_device_profile_persisted", False) is False
                assert device_profiles.load_profile(aid, email) is None

        # 同批既有外域同名 Cookie 又有真实 chatgpt.com Cookie 时，只认真实可信目标域的值
        mixed_cookies = [
            {"name": "oai-did", "value": "foreign-did", "domain": "example.invalid"},
            {"name": "oai-did", "value": "trusted-openai-did", "domain": ".chatgpt.com"},
        ]
        mixed_drv = SimpleNamespace(get_cookies=lambda: mixed_cookies, execute_script=lambda _s: facts)
        assert persist_roxy_registration_device_profile(aid, email, mixed_drv, opened) is True
        stored = device_profiles.load_profile(aid, email)
        assert stored is not None
        assert stored["device_id"] == "trusted-openai-did"
        assert stored["profile_tier"] == "birth"
