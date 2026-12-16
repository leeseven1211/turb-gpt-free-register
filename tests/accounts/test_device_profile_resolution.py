"""统一设备档案解析（Protocol / Rust 主副槽位）、F3 裸请求头同步与回环验证。"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
import threading
from unittest.mock import patch

from core.accounts.device_profile_service import (
    build_protocol_identity,
    is_rust_compatible_profile,
    resolve_account_device_identity,
    resolve_email_device_identity,
)
from core.auth.protocol.session import BrowserSession


def _win_chrome_profile(impersonate: str = "chrome146", major: str = "146") -> dict:
    return {
        "device_os": "Windows",
        "browser_os": "Windows",
        "browser_family": "chrome",
        "impersonate": impersonate,
        "chrome_major": major,
        "chrome_full_version": f"{major}.0.0.0",
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            f"AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{major}.0.0.0 Safari/537.36"
        ),
        "navigator_platform": "Win32",
        "sec_ch_ua_platform": '"Windows"',
        "sec_ch_ua": f'"Chromium";v="{major}", "Not?A_Brand";v="24", "Google Chrome";v="{major}"',
        "screen_width": 1920,
        "screen_height": 1080,
        "device_pixel_ratio": 1,
        "hardware_concurrency": 8,
        "device_memory": 8,
        "js_heap_size_limit": 4294967296,
    }


def test_build_protocol_identity_handles_windows_macos_safari_and_firefox():
    win_saved = {
        "device_id": "win-did",
        "impersonate": "chrome149",
        "profile_tier": "birth",
        "source": "registration_native",
        "browser_profile": _win_chrome_profile("chrome149", "149"),
    }
    win_id = build_protocol_identity(win_saved)
    assert win_id is not None
    assert win_id["device_id"] == "win-did"
    assert win_id["chrome_identity"]["impersonate"] in {"chrome149", "chrome146"}
    assert win_id["browser_profile"]["browser_os"] == "Windows"
    assert win_id["browser_profile"]["navigator_platform"] == "Win32"
    assert "Windows NT" in win_id["browser_profile"]["user_agent"]
    assert win_id["browser_profile"]["sec_ch_ua_platform"] == '"Windows"'

    safari_saved = {
        "device_id": "safari-did",
        "impersonate": "safari18_0",
        "browser_profile": {
            "browser_family": "safari",
            "browser_type": "mac_safari",
            "browser_os": "macOS",
            "navigator_platform": "MacIntel",
            "navigator_vendor": "Apple Computer, Inc.",
            "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Version/18.0 Safari/605.1.15",
            "send_client_hints": False,
            "screen_width": 1440,
            "screen_height": 900,
            "device_pixel_ratio": 2,
            "hardware_concurrency": 8,
            "device_memory": 8,
            "js_heap_size_limit": 4294967296,
        },
    }
    safari_id = build_protocol_identity(safari_saved)
    assert safari_id is not None
    assert safari_id["browser_profile"]["browser_family"] == "safari"
    assert safari_id["browser_profile"]["send_client_hints"] is False
    assert "Version/18.0 Safari/" in safari_id["browser_profile"]["user_agent"]

    ff_saved = {
        "device_id": "ff-did",
        "impersonate": "firefox144",
        "browser_profile": {
            "browser_family": "firefox",
            "browser_type": "firefox",
            "browser_os": "Windows",
            "navigator_platform": "Win32",
            "navigator_vendor": "",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0",
            "send_client_hints": False,
            "screen_width": 1920,
            "screen_height": 1080,
            "device_pixel_ratio": 1,
            "hardware_concurrency": 8,
            "device_memory": 8,
            "js_heap_size_limit": 4294967296,
        },
    }
    ff_id = build_protocol_identity(ff_saved)
    assert ff_id is not None
    assert ff_id["browser_profile"]["browser_family"] == "firefox"
    assert ff_id["browser_profile"]["send_client_hints"] is False
    assert "Firefox/144.0" in ff_id["browser_profile"]["user_agent"]


def test_resolve_account_device_identity_backfill_touch_and_rust_slots():
    mac_saved = {
        "device_id": "mac-did",
        "impersonate": "chrome152",
        "profile_tier": "birth",
        "source": "registration_roxy",
        "browser_profile": {
            "device_os": "macOS",
            "browser_os": "macOS",
            "chrome_major": "152",
            "impersonate": "chrome152",
            "screen_width": 1680,
            "screen_height": 1050,
            "device_pixel_ratio": 2,
            "hardware_concurrency": 8,
            "device_memory": 8,
            "js_heap_size_limit": 4294967296,
        },
        "secondary_profiles": {
            "rust": {
                "device_id": "rust-sec-did",
                "browser_profile": _win_chrome_profile("chrome146", "146"),
            }
        },
    }
    assert is_rust_compatible_profile(mac_saved) is False
    assert is_rust_compatible_profile({"device_id": "w", "browser_profile": _win_chrome_profile("chrome146", "146")}) is True

    with patch("core.storage.accounts.device_profiles.load_profile", return_value=None), \
         patch("core.storage.accounts.device_profile_backfill.backfill_existing_profile", return_value=mac_saved) as backfill, \
         patch("core.storage.accounts.device_profiles.touch_last_used") as touch:
        resolved = resolve_account_device_identity(12, "User@Example.test", target_kernel="protocol", allow_backfill=True, touch=True)
        rust_res = resolve_account_device_identity(12, "User@Example.test", target_kernel="rust", allow_backfill=True)

    assert resolved is not None and resolved["device_id"] == "mac-did"
    assert backfill.called
    touch.assert_called_once_with(12, "user@example.test")
    assert rust_res is not None
    assert rust_res["slot"] == "secondary_rust"
    assert rust_res["device_id"] == "rust-sec-did"

    no_slot = {**mac_saved, "secondary_profiles": {}}
    with patch("core.storage.accounts.device_profiles.load_profile", return_value=no_slot):
        rust_missing = resolve_account_device_identity(12, "user@example.test", target_kernel="rust", allow_backfill=False)
    assert rust_missing is not None
    assert rust_missing["slot"] == "secondary_rust_missing"
    assert rust_missing["device_id"] == ""


def test_resolve_device_identity_handles_storage_failures_without_leaking_pii(caplog):
    with patch("core.storage.accounts.device_profiles.load_profile", side_effect=RuntimeError("secret-db-detail")):
        assert resolve_account_device_identity(9, "secret@example.test") is None
    with patch("core.storage.accounts.get_account_by_email", side_effect=RuntimeError("secret-db-detail")):
        assert resolve_email_device_identity("secret@example.test") is None
    assert "secret@example.test" not in caplog.text
    assert "secret-db-detail" not in caplog.text


def test_browser_session_f3_prevents_wreq_default_macos_header_leak_on_loopback():
    captured_headers = []

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            captured_headers.append({k.lower(): v for k, v in self.headers.items()})
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        identity = {
            "device_id": "win-loopback-did",
            "browser_profile": _win_chrome_profile("chrome146", "146"),
        }
        session = BrowserSession(proxy="", detect_exit_geo=False, identity=identity)
        assert session.chrome_identity["impersonate"] == "chrome146"
        assert session.session.impersonate == "chrome146"
        url = f"http://127.0.0.1:{server.server_port}/probe"
        resp1 = session.session.get(url)
        assert resp1.status_code == 200
        session.reset_transport()
        resp2 = session.session.get(url)
        assert resp2.status_code == 200
        session.close()
    finally:
        server.shutdown()
        server.server_close()

    assert len(captured_headers) == 2
    for hdrs in captured_headers:
        assert "Windows NT" in hdrs.get("user-agent", "")
        assert hdrs.get("sec-ch-ua-platform") == '"Windows"'
        assert "Not?A_Brand" in hdrs.get("sec-ch-ua", "")
        assert "Macintosh" not in hdrs.get("user-agent", "")
        assert "macOS" not in hdrs.get("sec-ch-ua-platform", "")
        assert "Not-A.Brand" not in hdrs.get("sec-ch-ua", "")
