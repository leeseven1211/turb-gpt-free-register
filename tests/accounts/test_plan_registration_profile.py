"""套餐查询保留注册设备，并将 TLS 档位解析为当前传输支持的版本。"""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from config.browser import resolve_impersonate
from core.accounts.plans import service
from core.auth.protocol import session as protocol_session
from core.network.wreq_transport import Session, is_impersonate_supported, resolve_wreq_emulation
from core.storage.accounts import device_profiles


@pytest.fixture(autouse=True)
def enable_registration_profile(monkeypatch):
    monkeypatch.setenv("TURB_PLAN_REUSE_REGISTRATION_PROFILE", "1")


def saved_profile(impersonate="chrome146"):
    return {
        "device_id": "fixture-registration-device",
        "impersonate": impersonate,
        "browser_profile": {
            "impersonate": impersonate,
            "device_os": "Windows",
            "screen_width": 1920, "screen_height": 1080, "device_pixel_ratio": 1,
            "hardware_concurrency": 1, "device_memory": 1, "js_heap_size_limit": 1,
            "user_agent": "Fixture Registration Browser",
            "navigator_language": "en-US",
            "accept_language": "en-US,en;q=0.9",
            "send_client_hints": False,
        },
    }


@pytest.mark.parametrize("impersonate", ["chrome149", "chrome152", "chrome999"])
def test_unsupported_tls_resolves_supported_transport_and_preserves_device(impersonate):
    with Session(impersonate=impersonate) as transport:
        assert transport.impersonate == impersonate
    saved = saved_profile(impersonate)
    saved["browser_profile"].update({
        "screen_width": 1920, "screen_height": 1080,
        "viewport_width": 1200, "viewport_height": 800,
    })
    original = deepcopy(saved)
    expected_tls = resolve_impersonate(impersonate)
    with patch.object(device_profiles, "load_profile", return_value=saved), \
         patch.object(Session, "request", side_effect=AssertionError("测试禁止访问网络")):
        selected = service._plan_check_session(
            SimpleNamespace(proxy_url="http://route.invalid:8080"), 42, "fixture@example.test",
        )
        try:
            assert selected is not None
            assert selected.session.impersonate == expected_tls
            assert selected.browser_profile["impersonate"] == expected_tls
            assert selected.device_id == "fixture-registration-device"
            assert selected.browser_profile["device_os"] == "Windows"
            assert selected.browser_profile["browser_os"] == "Windows"
            assert selected.browser_profile["screen_width"] == 1920
            assert selected.browser_profile["screen_height"] == 1080
            assert selected.browser_profile["viewport_width"] == 1200
            assert selected.browser_profile["viewport_height"] == 800
            assert selected.proxy == "http://route.invalid:8080"
            assert selected.session.proxies == {
                "http": "http://route.invalid:8080", "https": "http://route.invalid:8080",
            }
            assert selected.get_chatgpt_headers()["oai-device-id"] == "fixture-registration-device"
            assert saved == original
            assert is_impersonate_supported(expected_tls)
            emulation, resolved_name = resolve_wreq_emulation(expected_tls)
            assert emulation is not None
            assert resolved_name == expected_tls
        finally:
            if selected is not None:
                selected.close()


def test_supported_profile_keeps_device_and_current_route_without_network():
    saved = saved_profile()
    original = deepcopy(saved)
    with patch.object(device_profiles, "load_profile", return_value=saved), \
         patch.object(Session, "request", side_effect=AssertionError("测试禁止访问网络")):
        selected = service._plan_check_session(
            SimpleNamespace(proxy_url="http://current-route.invalid:8080"), 42, "fixture@example.test",
        )
        try:
            assert selected is not None
            assert selected.device_id == "fixture-registration-device"
            assert selected.proxy == "http://current-route.invalid:8080"
            assert selected.session.proxies == {
                "http": "http://current-route.invalid:8080",
                "https": "http://current-route.invalid:8080",
            }
            assert selected.session.impersonate == "chrome146"
            assert selected.browser_profile["user_agent"] == "Fixture Registration Browser"
            assert selected.get_chatgpt_headers()["oai-device-id"] == "fixture-registration-device"
            assert saved == original
        finally:
            if selected is not None:
                selected.close()


@pytest.mark.parametrize("saved", [
    None,
    {},
    {"browser_profile": {"impersonate": "chrome146"}},
    {"device_id": "fixture-registration-device"},
    {"device_id": "fixture-registration-device", "browser_profile": []},
    {"device_id": "fixture", "browser_profile": {"screen_width": 1},
     "secondary_profiles": {"rust": saved_profile()}},
])
def test_missing_device_fields_do_not_create_session(saved):
    with patch.object(device_profiles, "load_profile", return_value=saved), \
         patch.object(protocol_session, "BrowserSession") as create:
        assert service._plan_check_session(
            SimpleNamespace(proxy_url="http://route.invalid:8080"), 42, "fixture@example.test",
        ) is None
    create.assert_not_called()


def test_profile_read_failure_uses_default_query_profile(caplog):
    with patch.object(device_profiles, "load_profile", side_effect=RuntimeError("测试读取失败")), \
         patch.object(protocol_session, "BrowserSession") as create:
        assert service._plan_check_session(
            SimpleNamespace(proxy_url="http://route.invalid:8080"), 42, "fixture@example.test",
        ) is None
    create.assert_not_called()
    assert "账号档案不可用" in caplog.text
    assert "测试读取失败" not in caplog.text
    assert "fixture@example.test" not in caplog.text


def test_disabled_profile_reuse_does_not_read_or_create_session(monkeypatch):
    monkeypatch.setenv("TURB_PLAN_REUSE_REGISTRATION_PROFILE", "0")
    with patch.object(device_profiles, "load_profile") as load, \
         patch.object(protocol_session, "BrowserSession") as create:
        assert service._plan_check_session(
            SimpleNamespace(proxy_url="http://route.invalid:8080"), 42, "fixture@example.test",
        ) is None
    load.assert_not_called()
    create.assert_not_called()
