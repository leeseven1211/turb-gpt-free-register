"""在每次加载浏览器配置时创建独立的静态画像数据。"""


def locale_defaults():
    country_locale_profile_map = {
        "JP": "jp", "CN": "cn", "HK": "hk", "TW": "tw", "US": "us", "CA": "us",
        "SG": "sg", "VN": "vn", "GB": "gb", "AU": "gb", "DE": "de", "FR": "fr", "NL": "nl",
    }

    browser_locale_profiles = {
        "jp": {"navigator_language": "ja-JP", "navigator_languages": ["ja-JP"], "accept_language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Asia/Tokyo", "timezone_offset_minutes": 9 * 60, "timezone_name": "Japan Standard Time"},
        "cn": {"navigator_language": "zh-CN", "navigator_languages": ["zh-CN"], "accept_language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Asia/Shanghai", "timezone_offset_minutes": 8 * 60, "timezone_name": "China Standard Time"},
        "us": {"navigator_language": "en-US", "navigator_languages": ["en-US"], "accept_language": "en-US,en;q=0.9", "timezone_iana": "America/Los_Angeles", "timezone_offset_minutes": -7 * 60, "timezone_name": "Pacific Daylight Time"},
        "sg": {"navigator_language": "en-SG", "navigator_languages": ["en-SG"], "accept_language": "en-SG,en-US;q=0.9,en;q=0.8", "timezone_iana": "Asia/Singapore", "timezone_offset_minutes": 8 * 60, "timezone_name": "Singapore Standard Time"},
        "vn": {"navigator_language": "vi-VN", "navigator_languages": ["vi-VN"], "accept_language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Asia/Ho_Chi_Minh", "timezone_offset_minutes": 7 * 60, "timezone_name": "Indochina Time"},
        "hk": {"navigator_language": "zh-HK", "navigator_languages": ["zh-HK"], "accept_language": "zh-HK,zh-TW;q=0.9,zh;q=0.8,en-US;q=0.7,en;q=0.6", "timezone_iana": "Asia/Hong_Kong", "timezone_offset_minutes": 8 * 60, "timezone_name": "Hong Kong Standard Time"},
        "tw": {"navigator_language": "zh-TW", "navigator_languages": ["zh-TW"], "accept_language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Asia/Taipei", "timezone_offset_minutes": 8 * 60, "timezone_name": "Taipei Standard Time"},
        "gb": {"navigator_language": "en-GB", "navigator_languages": ["en-GB"], "accept_language": "en-GB,en-US;q=0.9,en;q=0.8", "timezone_iana": "Europe/London", "timezone_offset_minutes": 1 * 60, "timezone_name": "British Summer Time"},
        "de": {"navigator_language": "de-DE", "navigator_languages": ["de-DE"], "accept_language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Europe/Berlin", "timezone_offset_minutes": 2 * 60, "timezone_name": "Central European Summer Time"},
        "fr": {"navigator_language": "fr-FR", "navigator_languages": ["fr-FR"], "accept_language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Europe/Paris", "timezone_offset_minutes": 2 * 60, "timezone_name": "Central European Summer Time"},
        "nl": {"navigator_language": "nl-NL", "navigator_languages": ["nl-NL"], "accept_language": "nl-NL,nl;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Europe/Amsterdam", "timezone_offset_minutes": 2 * 60, "timezone_name": "Central European Summer Time"},
    }

    timezone_names_by_iana = {
        "Asia/Tokyo": ("Japan Standard Time", "Japan Standard Time"),
        "Asia/Shanghai": ("China Standard Time", "China Standard Time"),
        "Asia/Singapore": ("Singapore Standard Time", "Singapore Standard Time"),
        "Asia/Ho_Chi_Minh": ("Indochina Time", "Indochina Time"),
        "Asia/Hong_Kong": ("Hong Kong Standard Time", "Hong Kong Standard Time"),
        "Asia/Taipei": ("Taipei Standard Time", "Taipei Standard Time"),
        "America/Los_Angeles": ("Pacific Standard Time", "Pacific Daylight Time"),
        "America/New_York": ("Eastern Standard Time", "Eastern Daylight Time"),
        "America/Chicago": ("Central Standard Time", "Central Daylight Time"),
        "America/Denver": ("Mountain Standard Time", "Mountain Daylight Time"),
        "America/Toronto": ("Eastern Standard Time", "Eastern Daylight Time"),
        "America/Vancouver": ("Pacific Standard Time", "Pacific Daylight Time"),
        "Europe/London": ("Greenwich Mean Time", "British Summer Time"),
        "Europe/Berlin": ("Central European Standard Time", "Central European Summer Time"),
        "Europe/Paris": ("Central European Standard Time", "Central European Summer Time"),
        "Europe/Amsterdam": ("Central European Standard Time", "Central European Summer Time"),
        "Australia/Sydney": ("Australian Eastern Standard Time", "Australian Eastern Daylight Time"),
        "UTC": ("Coordinated Universal Time", "Coordinated Universal Time"),
    }
    return country_locale_profile_map, browser_locale_profiles, timezone_names_by_iana


def sentinel_samples():
    # 这些列表必须与 sentinel/sentinel-runner.js 的 createBrowserContext 保持一致。
    navigator_proto_samples = [
        "createAuctionNonce−function createAuctionNonce() { [native code] }",
        "clearOriginJoinedAdInterestGroups−function clearOriginJoinedAdInterestGroups() { [native code] }",
        "updateAdInterestGroups−function updateAdInterestGroups() { [native code] }",
        "canLoadAdAuctionFencedFrame−function canLoadAdAuctionFencedFrame() { [native code] }",
        "gpu−[object GPU]",
        "getBattery−function getBattery() { [native code] }",
        "getGamepads−function getGamepads() { [native code] }",
        "javaEnabled−function javaEnabled() { [native code] }",
        "sendBeacon−function sendBeacon() { [native code] }",
        "vibrate−function vibrate() { [native code] }",
        "login−[object NavigatorLogin]",
    ]
    document_key_samples = [
        "currentScript", "scripts", "cookie", "URL", "documentURI", "referrer",
        "title", "characterSet", "charset", "compatMode", "contentType", "readyState",
        "visibilityState", "hidden", "hasFocus", "documentElement", "body",
        "addEventListener", "removeEventListener", "querySelector", "querySelectorAll",
        "getElementById", "getElementsByTagName", "createElement",
    ]
    window_key_samples = [
        "window", "self", "top", "parent", "frames", "navigator", "screen", "location",
        "localStorage", "sessionStorage", "history", "innerWidth", "innerHeight",
        "outerWidth", "outerHeight", "devicePixelRatio", "chrome", "performance", "crypto",
        "TextEncoder", "URL", "URLSearchParams", "AbortController",
        "locationbar", "scrollX", "scrollY", "ondevicemotion",
        "requestAnimationFrame", "queueMicrotask", "onfocus", "onblur", "onpageshow",
    ]

    script_src_samples = [
        "https://accounts.google.com/gsi/client",
        "https://chatgpt.com/cdn-cgi/challenge-platform/scripts/jsd/api.js?onload=jsdOnload",
        "https://sentinel.openai.com/sentinel/20260810913b/sdk.js",
    ]

    window_feature_flags = {
        "ai": 0,
        "InstallTrigger": 0,
        "cache": 0,
        "data": 0,
        "solana": 0,
        "dump": 0,
        # HAR 样本 p[24] 为 0；默认不暴露，必要时由画像开关启用。
        "requestIdleCallback": 0,
    }
    return navigator_proto_samples, document_key_samples, window_key_samples, script_src_samples, window_feature_flags


def desktop_profiles():
    # HAR 参考画像：由历史 Reqorder HAR 解码 p[0]/p[2]/p[16] 得出；原始抓包不入库。
    har_capture_base_profile = {"screen_width": 1680, "screen_height": 1050, "hardware_concurrency": 6, "device_memory": 8, "js_heap_size_limit": 4395630592, "device_pixel_ratio": 2}

    # 常见 macOS Chrome 桌面画像池。同一 session 内保持不变；不同 session 随机分散。
    # har_capture_base_profile 只是候选之一，不全局固定。
    browser_profile_pool = [
        har_capture_base_profile,
        {"screen_width": 1440, "screen_height": 900,  "hardware_concurrency": 8,  "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
        {"screen_width": 1512, "screen_height": 982,  "hardware_concurrency": 8,  "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
        {"screen_width": 1680, "screen_height": 1050, "hardware_concurrency": 8,  "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
        {"screen_width": 1728, "screen_height": 1117, "hardware_concurrency": 10, "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
        {"screen_width": 1800, "screen_height": 1169, "hardware_concurrency": 10, "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
        {"screen_width": 2056, "screen_height": 1329, "hardware_concurrency": 12, "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
    ]
    return har_capture_base_profile, browser_profile_pool
