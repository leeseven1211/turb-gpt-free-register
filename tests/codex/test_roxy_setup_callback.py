"""旧 Roxy 前置配置接收本轮 Session，兼容仅接收 driver 的旧回调。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from core.codex.roxy import oauth


SESSION = {"accessToken": "fixture-session-token", "user": {"email": "roxy@example.test"}}


def test_oauth_setup_receives_captured_session_without_changing_request_order():
    driver = MagicMock()
    opened = SimpleNamespace(profile_id="fixture-profile", raw={})
    order, received = [], []

    def fill(_driver, _email, _provider, url):
        order.append("chatgpt_login" if url == "https://chatgpt.com/auth/login" else "oauth_login")

    def setup(actual_driver, session_info=None):
        order.append("setup")
        received.append((actual_driver, session_info))
        return True

    with ExitStack() as stack:
        for target, kwargs in (
            ("core.codex.oauth._codex_auth_url_source", {"return_value": "cpa"}),
            ("core.codex.oauth._capture_cpa_credential_baseline", {"return_value": {"captured": False}}),
            ("core.codex.oauth._request_cpa_authorize_url", {"return_value": {
                "state": "fixture-state", "auth_url": "https://auth.openai.com/oauth/authorize?state=fixture-state",
            }}),
            ("core.codex.oauth._extract_code", {"return_value": "fixture-code"}),
            ("core.codex.oauth._submit_cpa_callback", {"return_value": {"message": "ok"}}),
            ("core.codex.oauth._save_cpa_local_record", {"return_value": None}),
            ("core.codex.roxy.oauth._detect_browser_kind", {"return_value": "roxy"}),
            ("core.browser.flow_policy.install_for_flow", {"return_value": MagicMock()}),
            ("core.codex.roxy.oauth._fill_email_and_otp", {"side_effect": fill}),
            ("core.auth.browser.selenium_auth.fetch_chatgpt_session", {"side_effect":
                lambda *_a, **_k: order.append("session") or SESSION}),
            ("core.codex.roxy.oauth._do_phone_verification_if_present", {"side_effect":
                lambda *_a, **_k: order.append("phone")}),
            ("core.codex.roxy.oauth._finish_consent_workspace", {"side_effect":
                lambda *_a, **_k: order.append("callback") or "http://localhost/callback?code=fixture-code&state=fixture-state"}),
            ("core.codex.roxy.oauth.human_delay", {}),
        ):
            stack.enter_context(patch(target, **kwargs))
        result = oauth._run_roxy_codex_oauth_once(
            "roxy@example.test", otp_provider=object(), force=True, existing_driver=driver,
            existing_opened=opened, reuse_existing_profile=True, clear_existing_state=False,
            before_oauth_setup=setup,
        )

    assert received == [(driver, SESSION)]
    assert received[0][1] is SESSION
    assert order == ["chatgpt_login", "session", "setup", "oauth_login", "phone", "callback"]
    assert result["callback_submitted"] is True


def test_session_aware_callback_receives_session_and_result_is_preserved():
    from core.codex.roxy.setup_callback import invoke_setup_callback

    received = []
    expected = object()
    def callback(driver, session_info):
        received.append((driver, session_info))
        return expected

    driver = object()
    assert invoke_setup_callback(callback, driver, SESSION) is expected
    assert received == [(driver, SESSION)]


def test_driver_only_callback_keeps_its_original_contract():
    from core.codex.roxy.setup_callback import invoke_setup_callback

    received = []
    def callback(driver):
        received.append(driver)
        return False

    driver = object()
    assert invoke_setup_callback(callback, driver, SESSION) is False
    assert received == [driver]


def test_keyword_only_session_callback_receives_session():
    from core.codex.roxy.setup_callback import invoke_setup_callback

    received = []
    def callback(driver, *, session_info):
        received.append((driver, session_info))
        return True

    driver = object()
    assert invoke_setup_callback(callback, driver, SESSION) is True
    assert received == [(driver, SESSION)]


def test_callback_internal_type_error_propagates_without_retrying():
    from core.codex.roxy.setup_callback import invoke_setup_callback

    calls = []
    def callback(driver, session_info=None):
        calls.append((driver, session_info))
        raise TypeError("fixture_callback_failure")

    with pytest.raises(TypeError, match="fixture_callback_failure"):
        invoke_setup_callback(callback, "driver", SESSION)
    assert calls == [("driver", SESSION)]


def test_incompatible_callback_is_not_invoked():
    from core.codex.roxy.setup_callback import invoke_setup_callback

    calls = []
    def callback(driver, session_info, required):
        calls.append((driver, session_info, required))

    with pytest.raises(TypeError):
        invoke_setup_callback(callback, "driver", SESSION)
    assert calls == []
