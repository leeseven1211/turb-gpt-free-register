"""P2 #1/#2/#3 专项回归：Cookie 安全属性保留、会话同步全量回滚与 Roxy 严格观测采集。"""
from __future__ import annotations

from http.cookiejar import Cookie
import os
from types import SimpleNamespace
from unittest.mock import patch

from cryptography.fernet import Fernet
import pytest

from core.auth.protocol.session import BrowserSession
from core.kernels.protocol.protocol_oss_2.upstream.fingerprint import generate_fingerprint
from core.network.wreq_transport import Session as WreqSession
from core.registration.device_profile_capture import (
    _copy_transport_cookies,
    project_snapshot_to_device_profile,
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


def _cookie(
    name: str,
    value: str | None,
    *,
    domain: str = ".chatgpt.com",
    path: str = "/backend-api",
    secure: bool = True,
    expires: int | None = 1893456000,
) -> Cookie:
    return Cookie(
        version=0, name=name, value=value, port=None, port_specified=False,
        domain=domain, domain_specified=bool(domain),
        domain_initial_dot=domain.startswith("."), path=path, path_specified=True,
        secure=secure, expires=expires, discard=(expires is None),
        comment=None, comment_url=None, rest={}, rfc2109=False,
    )


def _full_roxy_facts() -> dict:
    return {
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
        "navigator_platform": "Win32",
        "navigator_vendor": "Google Inc.",
        "navigator_language": "en-US",
        "navigator_languages": ["en-US", "en"],
        "hardware_concurrency": 8,
        "device_memory": 8,
        "max_touch_points": 0,
        "screen_width": 1920,
        "screen_height": 1080,
        "screen_avail_width": 1920,
        "screen_avail_height": 1040,
        "outer_width": 1920,
        "outer_height": 1040,
        "viewport_width": 1920,
        "viewport_height": 953,
        "color_depth": 24,
        "device_pixel_ratio": 1.0,
        "timezone_iana": "America/New_York",
        "js_heap_size_limit": 4294967296,
        "webgl_vendor": "Google Inc. (NVIDIA)",
        "webgl_renderer": "ANGLE (NVIDIA, D3D11)",
        "uad": {"platform": "Windows", "mobile": False, "brands": [{"brand": "Chromium", "version": "146"}]},
    }


def test_copy_transport_cookies_and_upgrade_preserve_secure_and_expires():
    recorded: list[tuple] = []

    class FakeCookies:
        def set(self, name, value, **kwargs):
            recorded.append((name, value, kwargs))

    old_t = SimpleNamespace(cookies=SimpleNamespace(jar=[
        _cookie("__Secure-next-auth.session-token", "tok", domain=".chatgpt.com", path="/api", secure=True, expires=1893456000),
        _cookie("empty_tok", None, domain="auth.openai.com", path="/", secure=False, expires=None),
    ]))
    new_t = SimpleNamespace(cookies=FakeCookies())
    _copy_transport_cookies(old_t, new_t)
    assert recorded == [
        ("__Secure-next-auth.session-token", "tok", {
            "domain": ".chatgpt.com", "path": "/api", "secure": True, "expires": 1893456000,
        }),
        ("empty_tok", "", {
            "domain": "auth.openai.com", "path": "/", "secure": False, "expires": None,
        }),
    ]

    # 真实 WreqSession 切档（chrome152 -> chrome146）时迁移 Cookie 并保留已有 oai-did 安全属性
    session = BrowserSession(proxy="", detect_exit_geo=False)
    try:
        orig_transport = session.session
        orig_transport.cookies.set(
            "__Secure-next-auth.session-token", "secret-cookie",
            domain=".chatgpt.com", path="/backend-api", secure=True, expires=1893456000,
        )
        orig_transport.cookies.set(
            "oai-did", "native-device",
            domain=".chatgpt.com", path="/", secure=True, expires=1893456123,
        )
        assert sync_postprocess_session(session, _native_registration_snapshot()) is True
        assert session.session is not orig_transport
        assert session.session.impersonate == "chrome146"
        migrated = {
            (c.name, c.domain, c.path): c for c in session.session.cookies.jar
        }
        tok = migrated[("__Secure-next-auth.session-token", ".chatgpt.com", "/backend-api")]
        assert tok.value == "secret-cookie" and tok.secure is True and tok.expires == 1893456000
        did = migrated[("oai-did", ".chatgpt.com", "/")]
        assert did.value == "native-device" and did.secure is True and did.expires == 1893456123
    finally:
        session.close()


@pytest.mark.parametrize("failure_mode", ["ctor", "copy_cookies", "headers_replace", "headers_same_transport"])
def test_sync_postprocess_session_full_rollback_on_failure(failure_mode):
    session = BrowserSession(proxy="", detect_exit_geo=False)
    try:
        snap = _native_registration_snapshot()
        if failure_mode == "headers_same_transport":
            # 使旧传输与目标同档位，验证不换 transport 时的完整回滚
            snap["raw_payload"]["impersonate"] = str(session.session.impersonate)
        orig_did = session.device_id
        orig_profile = session.browser_profile
        orig_chrome = session.chrome_identity
        orig_transport = session.session
        orig_headers = dict(orig_transport.headers)
        orig_oai_attrs = {
            (c.domain, c.path): (c.value, c.secure, c.expires)
            for c in orig_transport.cookies.jar if c.name == "oai-did"
        }

        created_new: list = []
        orig_close = orig_transport.close
        old_closed = {"count": 0}
        orig_transport.close = lambda: (old_closed.__setitem__("count", old_closed["count"] + 1), orig_close())[1]

        def tracked_wreq(**kw):
            inst = WreqSession(**kw)
            inst_orig_close = inst.close
            inst.closed = False

            def mark_closed():
                inst.closed = True
                return inst_orig_close()

            inst.close = mark_closed
            created_new.append(inst)
            return inst

        def fail_sync_headers():
            session.session.headers["User-Agent"] = "mutated-before-fail"
            raise RuntimeError("headers_boom")

        with (
            patch("core.network.wreq_transport.Session", side_effect=(
                RuntimeError("ctor_boom") if failure_mode == "ctor" else tracked_wreq
            )),
            patch("core.registration.device_profile_capture._copy_transport_cookies", side_effect=(
                RuntimeError("cookie_boom") if failure_mode == "copy_cookies" else _copy_transport_cookies
            )),
            patch.object(session, "sync_default_headers", side_effect=(
                fail_sync_headers if failure_mode in {"headers_replace", "headers_same_transport"}
                else session.sync_default_headers
            )),
        ):
            ok = sync_postprocess_session(session, snap)

        assert ok is False
        assert session.device_id == orig_did
        assert session.browser_profile is orig_profile
        assert session.chrome_identity is orig_chrome
        assert session.session is orig_transport
        assert not hasattr(session, "_synced_registration_snapshot_marker")
        assert old_closed["count"] == 0
        assert dict(orig_transport.headers) == orig_headers
        assert {
            (c.domain, c.path): (c.value, c.secure, c.expires)
            for c in orig_transport.cookies.jar if c.name == "oai-did"
        } == orig_oai_attrs
        for inst in created_new:
            assert inst.closed is True
    finally:
        session.close()


class StrictDeviceCaptureStorageTests(PostgresTestCase):
    def setUp(self):
        self.key_patch = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        self.key_patch.start()
        self.addCleanup(self.key_patch.stop)
        account_record_access.initialize_record_schema()

    def test_roxy_and_oss2_reject_missing_or_default_fabricated_observations(self):
        email = "strict-roxy@example.test"
        aid = int(team_registration_records.create_account({"email": email}))
        opened_base = SimpleNamespace(
            profile_id="rp-strict",
            raw={"data": {"deviceId": "raw-fallback-should-ignore", "os": "Windows"}},
            device_capture_snapshot={"capture_kind": "registration", "operation": "registration"},
        )

        # 1) 无真实 oai-did Cookie（仅 profile_id/raw.deviceId）与仅有合成 UA 的场景不得落库或置已写标记
        no_cookie_driver = SimpleNamespace(get_cookies=lambda: [], execute_script=lambda _s: _full_roxy_facts())
        assert capture_roxy_device_profile(no_cookie_driver, opened_base) is None
        assert persist_roxy_registration_device_profile(aid, email, no_cookie_driver, opened_base) is False
        assert getattr(opened_base, "_device_profile_persisted", False) is False
        assert device_profiles.load_profile(aid, email) is None

        ua_only_driver = SimpleNamespace(
            get_cookies=lambda: [{"name": "oai-did", "value": "roxy-real-did", "domain": ".chatgpt.com"}],
            execute_script=lambda _s: {"user_agent": "Mozilla/5.0 Chrome/146.0.0.0 Safari/537.36"},
        )
        assert capture_roxy_device_profile(ua_only_driver, opened_base) is None
        assert persist_roxy_registration_device_profile(aid, email, ua_only_driver, opened_base) is False
        assert device_profiles.load_profile(aid, email) is None

        # 2) 6 项必填任一缺失/0/False/NaN，及 OS 冲突/非 Chrome UA 均拒绝
        cookies = [{"name": "oai-did", "value": "roxy-real-did", "domain": ".chatgpt.com"}]
        for field in (
            "screen_width", "screen_height", "device_pixel_ratio",
            "hardware_concurrency", "device_memory", "js_heap_size_limit",
        ):
            for bad_val in (None, 0, False, -1, float("nan")):
                facts = _full_roxy_facts()
                facts[field] = bad_val
                drv = SimpleNamespace(get_cookies=lambda: cookies, execute_script=lambda _s, f=facts: f)
                assert capture_roxy_device_profile(drv, opened_base) is None

        bad_os_facts = _full_roxy_facts()
        bad_os_facts["navigator_platform"] = "MacIntel"  # 与 Windows NT UA 及 uad.platform="Windows" 冲突
        assert capture_roxy_device_profile(
            SimpleNamespace(get_cookies=lambda: cookies, execute_script=lambda _s: bad_os_facts), opened_base,
        ) is None

        # 3) 仅完整观测必填项、不含可选字段时成功落库，且绝不伪造未观测可选字段
        minimal_facts = {
            "user_agent": _full_roxy_facts()["user_agent"],
            "navigator_platform": "Win32",
            "screen_width": 1600,
            "screen_height": 900,
            "device_pixel_ratio": 1.25,
            "hardware_concurrency": 6,
            "device_memory": 8,
            "js_heap_size_limit": 2147483648,
        }
        minimal_driver = SimpleNamespace(get_cookies=lambda: cookies, execute_script=lambda _s: minimal_facts)
        assert persist_roxy_registration_device_profile(aid, email, minimal_driver, opened_base) is True
        assert getattr(opened_base, "_device_profile_persisted", False) is True
        stored = device_profiles.load_profile(aid, email)
        assert stored is not None
        assert stored["device_id"] == "roxy-real-did"
        assert stored["profile_tier"] == "birth"
        assert stored["source"] == "registration_roxy"
        bp = stored["browser_profile"]
        assert bp["screen_width"] == 1600 and bp["hardware_concurrency"] == 6
        for omitted in ("color_depth", "outer_width", "viewport_width", "navigator_vendor", "navigator_language"):
            assert omitted not in bp

        # 4) protocol_oss_2 缺失必填屏幕或硬件数据时返回 None，不捏造 1920x1080/8 核
        raw_chrome = generate_fingerprint(browser_type="chrome")
        raw_chrome.pop("screen_width", None)
        raw_chrome.pop("screen", None)
        assert project_snapshot_to_device_profile({
            "capture_kind": "registration", "operation": "registration",
            "profile_driver": "protocol_oss_2", "device_id": "oss2-bad", "raw_payload": raw_chrome,
        }) is None
