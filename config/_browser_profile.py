"""完整浏览器画像的字段构造和自洽性检查。"""
from types import ModuleType


def _apply_common_locale_and_samples(
    profile: dict, locale: dict, geo: dict | None, *, settings: ModuleType,
) -> None:
    profile_tz = str(profile.get("timezone_iana") or "").strip()
    if profile_tz and (
        "timezone_offset_minutes" not in profile or "timezone_name" not in profile
    ):
        tz_offset, tz_name = settings._resolve_timezone_facts(
            profile_tz,
            int(locale["timezone_offset_minutes"]),
            str(locale["timezone_name"]),
        )
    else:
        tz_offset = int(profile.get("timezone_offset_minutes", locale["timezone_offset_minutes"]))
        tz_name = str(profile.get("timezone_name") or locale["timezone_name"])

    profile.update({
        "locale_profile": locale.get("locale_profile", settings.BROWSER_LOCALE_PROFILE),
        "geo": dict(geo or {}),
        "timezone_iana": profile_tz or locale["timezone_iana"],
        "timezone_offset_minutes": tz_offset,
        "timezone_name": tz_name,
        "navigator_language": profile.get("navigator_language") or locale["navigator_language"],
        "navigator_languages": list(
            profile.get("navigator_languages") or locale["navigator_languages"]
        ),
        "accept_language": profile.get("accept_language") or locale["accept_language"],
        "navigator_proto_samples": list(settings.NAVIGATOR_PROTO_SAMPLES),
        "document_key_samples": list(settings.DOCUMENT_KEY_SAMPLES),
        "window_key_samples": list(settings.WINDOW_KEY_SAMPLES),
        "script_src_samples": list(settings.SCRIPT_SRC_SAMPLES),
        "build_id": __import__("config.openai_protocol", fromlist=["OPENAI_BUILD_ID"]).OPENAI_BUILD_ID,
    })


def build_profile(
    profile: dict, locale: dict, geo: dict | None, chrome: dict[str, str], *, settings: ModuleType,
) -> dict:
    """使用调用方当前的浏览器配置逐项补全画像。"""
    browser_family = str(profile.get("browser_family") or "").strip().lower()
    browser_type = str(profile.get("browser_type") or "").strip().lower()
    if browser_family in {"safari", "firefox"} or browser_type in {"mac_safari", "ios_safari", "firefox"}:
        _apply_common_locale_and_samples(profile, locale, geo, settings=settings)
        flags = dict(settings.WINDOW_FEATURE_FLAGS)
        if browser_family == "safari" or browser_type in {"mac_safari", "ios_safari"}:
            flags["requestIdleCallback"] = 0
        profile.setdefault("window_feature_flags", flags)
        profile["send_client_hints"] = False
        return profile

    # 复用别的驱动（如 rust/Windows）留下的设备画像时，整套 OS 相关字段必须跟着画像走，
    # 否则会出现“Windows 的 UA + macOS 的 client hints”这种一眼假的组合。
    device_os = str(profile.get("device_os") or profile.get("browser_os") or "").strip()
    windows_device = device_os.lower() == "windows"
    if windows_device:
        chrome_major = str(chrome.get("major") or profile.get("chrome_major") or settings.CHROME_MAJOR)
        profile_major = str(profile.get("chrome_major") or "").strip()
        same_major = (not profile_major) or (profile_major == chrome_major)
        chrome_full_version = str(
            (profile.get("chrome_full_version") if same_major else "")
            or chrome.get("full_version") or f"{chrome_major}.0.0.0"
        )
        full_build = settings._browser_profile_defaults.resolve_chrome_full_build_version(
            chrome_major, chrome_full_version,
        )
        user_agent = str(
            (profile.get("user_agent") if same_major else "")
            or chrome.get("user_agent")
            or f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
               f"(KHTML, like Gecko) Chrome/{chrome_full_version} Safari/537.36"
        )
        sec_ch_ua = str(
            (profile.get("sec_ch_ua") if same_major else "")
            or chrome.get("sec_ch_ua") or settings.format_chromium_sec_ch_ua(chrome_major)
        )
        sec_ch_ua_full_version_list = str(
            (profile.get("sec_ch_ua_full_version_list") if same_major else "")
            or chrome.get("sec_ch_ua_full_version_list")
            or settings.format_chromium_sec_ch_ua_full_version_list(full_build)
        )
    else:
        chrome_major = str(chrome.get("major") or settings.CHROME_MAJOR)
        chrome_full_version = str(chrome.get("full_version") or settings.CHROME_FULL_VERSION)
        user_agent = str(chrome.get("user_agent") or settings.USER_AGENT)
        sec_ch_ua = str(chrome.get("sec_ch_ua") or settings.SEC_CH_UA)
        sec_ch_ua_full_version_list = str(
            chrome.get("sec_ch_ua_full_version_list") or settings.SEC_CH_UA_FULL_VERSION_LIST
        )

    _apply_common_locale_and_samples(profile, locale, geo, settings=settings)
    profile.update({
        "browser_family": settings.BROWSER_FAMILY,
        "browser_os": "Windows" if windows_device else settings.BROWSER_OS,
        "navigator_platform": "Win32" if windows_device else settings.NAVIGATOR_PLATFORM,
        "navigator_vendor": settings.NAVIGATOR_VENDOR,
        "user_agent_data_platform": "Windows" if windows_device else settings.USER_AGENT_DATA_PLATFORM,
        "safari_version": settings.SAFARI_VERSION,
        "safari_webkit_version": settings.SAFARI_WEBKIT_VERSION,
        "chrome_major": chrome_major,
        "chrome_full_version": chrome_full_version,
        "user_agent": user_agent,
        "send_client_hints": settings.SEND_CLIENT_HINTS,
        "sec_ch_ua": sec_ch_ua,
        "sec_ch_ua_platform": str(profile.get("sec_ch_ua_platform") or ('"Windows"' if windows_device else settings.SEC_CH_UA_PLATFORM)),
        "sec_ch_ua_platform_version": str(
            profile.get("sec_ch_ua_platform_version") or ('"15.0.0"' if windows_device else settings.SEC_CH_UA_PLATFORM_VERSION)
        ),
        "sec_ch_ua_arch": str(profile.get("sec_ch_ua_arch") or ('"x86"' if windows_device else settings.SEC_CH_UA_ARCH)),
        "sec_ch_ua_bitness": str(profile.get("sec_ch_ua_bitness") or settings.SEC_CH_UA_BITNESS),
        "sec_ch_ua_model": str(profile.get("sec_ch_ua_model") or settings.SEC_CH_UA_MODEL),
        "sec_ch_ua_full_version_list": sec_ch_ua_full_version_list,
        "sec_ch_ua_mobile": str(profile.get("sec_ch_ua_mobile") or settings.SEC_CH_UA_MOBILE),
        "window_feature_flags": dict(settings.WINDOW_FEATURE_FLAGS),
    })
    # Sentinel VM 与 HTTP 指纹必须使用同一组 screen/window/viewport/GPU 画像。
    screen_width = int(profile.get("screen_width", 1680))
    screen_height = int(profile.get("screen_height", 1050))
    profile.setdefault("screen_avail_width", screen_width)
    profile.setdefault("screen_avail_height", max(0, screen_height - 25))
    profile.setdefault("color_depth", 24)
    profile.setdefault("outer_width", int(profile["screen_avail_width"]))
    profile.setdefault("outer_height", int(profile["screen_avail_height"]))
    profile.setdefault("viewport_width", int(profile["outer_width"]))
    profile.setdefault("viewport_height", max(0, int(profile["outer_height"]) - 87))
    cores = int(profile.get("hardware_concurrency", 8))
    if windows_device:
        # Windows 上 Chrome 走 D3D11 ANGLE；沿用 Apple Metal 字符串会自相矛盾。
        profile.setdefault("webgl_vendor", "Google Inc. (NVIDIA)")
        profile.setdefault(
            "webgl_renderer",
            "ANGLE (NVIDIA, NVIDIA GeForce GTX 1660 SUPER Direct3D11 vs_5_0 ps_5_0, D3D11)",
        )
    else:
        chip = "Apple M2 Max" if cores >= 12 else "Apple M2 Pro" if cores >= 10 else "Apple M2"
        profile.setdefault("webgl_vendor", "Google Inc. (Apple)")
        profile.setdefault(
            "webgl_renderer",
            f"ANGLE (Apple, ANGLE Metal Renderer: {chip}, Unspecified Version)",
        )
    return profile


def validate_profile(profile: dict, *, settings: ModuleType) -> list[str]:
    """返回画像内部矛盾点，主要用于日志/自测。"""
    issues: list[str] = []
    ua = str(profile.get("user_agent") or "")
    family = str(profile.get("browser_family") or settings.BROWSER_FAMILY).strip().lower()
    if family == "safari":
        if "Safari/" not in ua or "Chrome/" in ua or "Chromium/" in ua:
            issues.append("Safari UA 不一致")
        if profile.get("send_client_hints"):
            issues.append("Safari 不应发送 Chromium Client Hints")
        return issues
    if family == "firefox":
        if "Firefox/" not in ua or "Chrome/" in ua:
            issues.append("Firefox UA 不一致")
        if profile.get("send_client_hints"):
            issues.append("Firefox 不应发送 Chromium Client Hints")
        return issues
    if f"Chrome/{profile.get('chrome_full_version')}" not in ua:
        issues.append("UA 与 chrome_full_version 不一致")
    if profile.get("browser_os") == "macOS":
        if "Macintosh; Intel Mac OS X" not in ua:
            issues.append("macOS 画像但 UA 不是 Macintosh")
        if str(profile.get("navigator_platform") or "") != "MacIntel":
            issues.append("macOS 画像但 navigator.platform 不是 MacIntel")
        if "macOS" not in str(profile.get("sec_ch_ua_platform") or ""):
            issues.append("macOS 画像但 sec-ch-ua-platform 不是 macOS")
    if profile.get("browser_os") == "Windows":
        if "Windows NT" not in ua:
            issues.append("Windows 画像但 UA 不是 Windows NT")
        if str(profile.get("navigator_platform") or "") != "Win32":
            issues.append("Windows 画像但 navigator.platform 不是 Win32")
        if "Windows" not in str(profile.get("sec_ch_ua_platform") or ""):
            issues.append("Windows 画像但 sec-ch-ua-platform 不是 Windows")
    if not profile.get("navigator_language"):
        issues.append("navigator_language 为空")
    languages = profile.get("navigator_languages") or []
    if profile.get("navigator_language") and profile.get("navigator_language") not in languages:
        issues.append("navigator.language 不在 navigator.languages 中")
    # requestIdleCallback 是否暴露由画像决定。
    return issues
