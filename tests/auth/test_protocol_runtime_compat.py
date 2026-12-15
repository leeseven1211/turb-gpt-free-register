"""协议 HTTP 传输与本机 wreq 能力的兼容性回归测试。"""

from datetime import datetime, timezone
import json
from types import SimpleNamespace
from unittest.mock import patch

from config.browser import (
    IMPERSONATE,
    SEC_CH_UA,
    _build_locale_from_geo,
    _resolve_timezone_facts,
    build_browser_environment,
    resolve_chrome_identity,
    resolve_impersonate,
)
from core.auth.protocol import openai_auth
from core.network.wreq_transport import supported_impersonate_names


def test_configured_impersonate_falls_back_to_runtime_chrome_alias_when_needed():
    supported = supported_impersonate_names()
    resolved = resolve_impersonate("chrome999")

    assert resolved in supported
    assert resolved.startswith("chrome")


def test_supported_impersonate_value_is_preserved():
    supported = supported_impersonate_names()
    sample = next(item for item in sorted(supported) if item.startswith("chrome1"))

    assert IMPERSONATE == "chrome152"
    assert resolve_impersonate(sample) == sample
    assert resolve_impersonate(IMPERSONATE) in supported


def test_runtime_chrome_fallback_keeps_tls_http_and_sentinel_versions_equal():
    identity = resolve_chrome_identity("chrome999")
    profile = build_browser_environment(chrome_identity=identity)

    assert identity["impersonate"] in supported_impersonate_names()
    assert f'Chrome/{identity["full_version"]}' in profile["user_agent"]
    assert f'v="{identity["major"]}"' in profile["sec_ch_ua"]
    assert profile["chrome_major"] == identity["major"]
    assert identity["full_build_version"] in identity["sec_ch_ua_full_version_list"]
    assert SEC_CH_UA == '"Chromium";v="152", "Not?A_Brand";v="24", "Google Chrome";v="152"'
    assert identity["sec_ch_ua"].startswith('"Chromium";v=')
    assert '"Not?A_Brand";v="24"' in identity["sec_ch_ua"]


def test_timezone_name_and_offset_adapt_to_standard_and_daylight_time():
    winter = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
    summer = datetime(2026, 7, 15, 12, 0, tzinfo=timezone.utc)

    assert _resolve_timezone_facts("America/Los_Angeles", 0, now=winter) == (-480, "Pacific Standard Time")
    assert _resolve_timezone_facts("America/Los_Angeles", 0, now=summer) == (-420, "Pacific Daylight Time")
    assert _resolve_timezone_facts("Europe/London", 0, now=winter) == (0, "Greenwich Mean Time")
    assert _resolve_timezone_facts("Europe/London", 0, now=summer) == (60, "British Summer Time")
    assert _resolve_timezone_facts("Europe/Berlin", 0, now=winter) == (60, "Central European Standard Time")
    assert _resolve_timezone_facts("Europe/Berlin", 0, now=summer) == (120, "Central European Summer Time")

    with patch("config.browser.AUTO_BROWSER_LOCALE_FROM_IP", True):
        us_winter = _build_locale_from_geo({"country": "US"}, now=winter)
        assert us_winter["timezone_iana"] == "America/Los_Angeles"
        assert us_winter["timezone_offset_minutes"] == -480
        assert us_winter["timezone_name"] == "Pacific Standard Time"

        us_summer = _build_locale_from_geo({"country": "US"}, now=summer)
        assert us_summer["timezone_offset_minutes"] == -420
        assert us_summer["timezone_name"] == "Pacific Daylight Time"


def test_authorize_continue_uses_raw_session_observer_token_header():
    session = SimpleNamespace(
        device_id="device-id",
        browser_profile={"user_agent": "Mozilla/5.0"},
        sentinel_sid="sentinel-sid",
        auth_cookie_header=lambda: "oai-did=device-id",
    )
    runner_output = json.dumps(
        {
            "p": "proof",
            "c": "challenge",
            "id": "device-id",
            "flow": "authorize_continue",
            "_so": '{"so":"raw-session-observer-token","c":"challenge"}',
        }
    )

    with patch.object(openai_auth, "generate_sentinel_token", return_value=runner_output):
        sentinel_header, so_header = openai_auth.build_sentinel_header(
            session,
            {"token": "challenge"},
            "authorize_continue",
        )

    assert json.loads(sentinel_header) == {
        "p": "proof",
        "c": "challenge",
        "id": "device-id",
        "flow": "authorize_continue",
    }
    assert so_header == '{"so":"raw-session-observer-token","c":"challenge"}'


def test_registration_flows_wrap_session_observer_token_but_authorize_continue_does_not():
    session = SimpleNamespace(
        device_id="device-id",
        browser_profile={"user_agent": "Mozilla/5.0"},
        sentinel_sid="sentinel-sid",
        sentinel_iframe_sid="iframe-sid",
        auth_cookie_header=lambda: "oai-did=device-id",
    )
    complete_so_token = '{"so":"raw-session-observer-token","c":"challenge"}'
    runner_output = json.dumps(
        {
            "p": "proof",
            "c": "challenge",
            "_so": complete_so_token,
        }
    )

    with patch.object(openai_auth, "generate_sentinel_token", return_value=runner_output):
        for flow in ("username_password_create", "email_otp_validate", "oauth_create_account"):
            _sentinel_header, so_header = openai_auth.build_sentinel_header(
                session,
                {"token": "challenge"},
                flow,
            )
            wrapped = json.loads(so_header)
            assert wrapped == {
                "so": complete_so_token,
                "c": "challenge",
                "id": "device-id",
                "flow": flow,
            }

        _sentinel_header, so_header = openai_auth.build_sentinel_header(
            session,
            {"token": "challenge"},
            "authorize_continue",
        )
        assert so_header == complete_so_token
