"""套餐查询只复用当前传输支持的注册画像，缺失时沿用默认画像。"""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from curl_cffi.requests import Session

from core.accounts.plans import service
from core.auth.protocol import session as protocol_session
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
            "user_agent": "Fixture Registration Browser",
            "navigator_language": "en-US",
            "accept_language": "en-US,en;q=0.9",
            "send_client_hints": False,
        },
    }


@pytest.mark.parametrize("impersonate", ["chrome149", "chrome152"])
def test_unsupported_profile_falls_back_before_lazy_transport_failure(impersonate):
    # curl 构造器接受未知档位，不能靠构造异常触发默认画像回退。
    with Session(impersonate=impersonate) as transport:
        assert transport.impersonate == impersonate
    with patch.object(device_profiles, "load_profile", return_value=saved_profile(impersonate)), \
         patch.object(protocol_session, "BrowserSession") as create:
        selected = service._plan_check_session(
            SimpleNamespace(proxy_url="http://route.invalid:8080"), 42, "fixture@example.test",
        )
    assert selected is None
    create.assert_not_called()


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
])
def test_missing_device_fields_do_not_create_session(saved):
    with patch.object(device_profiles, "load_profile", return_value=saved), \
         patch.object(protocol_session, "BrowserSession") as create:
        assert service._plan_check_session(
            SimpleNamespace(proxy_url="http://route.invalid:8080"), 42, "fixture@example.test",
        ) is None
    create.assert_not_called()


def test_profile_read_failure_uses_default_query_profile():
    with patch.object(device_profiles, "load_profile", side_effect=RuntimeError("测试读取失败")), \
         patch.object(protocol_session, "BrowserSession") as create:
        assert service._plan_check_session(
            SimpleNamespace(proxy_url="http://route.invalid:8080"), 42, "fixture@example.test",
        ) is None
    create.assert_not_called()


def test_disabled_profile_reuse_does_not_read_or_create_session(monkeypatch):
    monkeypatch.setenv("TURB_PLAN_REUSE_REGISTRATION_PROFILE", "0")
    with patch.object(device_profiles, "load_profile") as load, \
         patch.object(protocol_session, "BrowserSession") as create:
        assert service._plan_check_session(
            SimpleNamespace(proxy_url="http://route.invalid:8080"), 42, "fixture@example.test",
        ) is None
    load.assert_not_called()
    create.assert_not_called()
