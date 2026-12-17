"""无凭据的 Rust 原始设备与稳定画像样本。"""
from copy import deepcopy


RAW = {
    "fingerprint_id": "fp_fixture_original", "browser_type": "chrome",
    "browser_family": "chrome", "country_code": "JP",
    "browser_version": "149.0.0.0", "chrome_major": "149",
    "chrome_full_version": "149.0.7778.180", "emulation": "Chrome149",
    "impersonate": "chrome149",
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
    "accept_language": "ja-JP,en-US;q=0.9,en;q=0.8",
    "sec_ch_ua": '"Chromium";v="149", "Not?A_Brand";v="24", "Google Chrome";v="149"',
    "sec_ch_ua_mobile": "?0", "sec_ch_ua_platform": '"Windows"',
    "ua_full_version_list": '"Chromium";v="149.0.7778.180", "Not?A_Brand";v="24.0.0.0", "Google Chrome";v="149.0.7778.180"',
    "ua_arch": "x86", "ua_bitness": "64", "ua_model": '""',
    "ua_platform_version": "15.0.0", "lang": "ja-JP", "locale": "ja-JP",
    "lang_full": "ja-JP,en-US;q=0.9,en;q=0.8", "platform": "Win32",
    "vendor": "Google Inc.", "hardware_concurrency": 12, "device_memory": 8,
    "max_touch_points": 0, "is_mobile": False, "has_touch": False,
    "device_pixel_ratio": 1.25, "screen_width": 1920, "screen_height": 1080,
    "viewport_w": 1920, "viewport_h": 1080, "timezone": "Asia/Tokyo",
}

PROFILE = {
    "device_os": "Windows", "browser_os": "Windows", "browser_family": "chrome",
    "user_agent_data_platform": "Windows", "navigator_platform": "Win32",
    "navigator_vendor": "Google Inc.", "navigator_language": "ja-JP",
    "navigator_languages": ["ja-JP", "en-US", "en"],
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
    "accept_language": "ja-JP,en-US;q=0.9,en;q=0.8", "timezone_iana": None,
    "screen_width": 1920, "screen_height": 1080, "screen_avail_width": 1920,
    "screen_avail_height": 1080, "outer_width": 1920, "outer_height": 1160,
    "viewport_width": 1920, "viewport_height": 1080, "color_depth": 24,
    "device_pixel_ratio": 1.25, "hardware_concurrency": 12, "device_memory": 8,
    "max_touch_points": 0, "js_heap_size_limit": 4294967296,
    "chrome_major": "149", "chrome_full_version": "149.0.0.0",
    "impersonate": "chrome149", "send_client_hints": True,
    "sec_ch_ua": '"Chromium";v="149", "Not?A_Brand";v="24", "Google Chrome";v="149"',
    "sec_ch_ua_mobile": "?0", "sec_ch_ua_platform": '"Windows"',
    "sec_ch_ua_platform_version": "15.0.0", "sec_ch_ua_arch": "x86",
    "sec_ch_ua_bitness": "64", "sec_ch_ua_model": '""',
    "sec_ch_ua_full_version_list": '"Chromium";v="149.0.7778.180", "Not?A_Brand";v="24.0.0.0", "Google Chrome";v="149.0.7778.180"',
}


def saved_profile(device_id="rust-device"):
    return {"device_id": device_id, "browser_profile": deepcopy(PROFILE)}


def snapshot(device_id="rust-device", **overrides):
    return {
        "profile_driver": "sentinel_rs", "profile_source": "runtime",
        "capture_kind": "operation", "operation": "refresh_at",
        "device_id": device_id, "raw_payload": deepcopy(RAW), **overrides,
    }
