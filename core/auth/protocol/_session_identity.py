"""Protocol BrowserSession 的跨驱动 Chrome/OS 身份派生与默认头同步（F3）。"""
from __future__ import annotations

import re
from typing import Any


def derive_chrome_identity_from_identity(
    identity: Any,
    identity_profile: dict | None,
    *,
    configured_chrome: dict[str, str],
) -> dict[str, str]:
    """当调用方传入 identity 却未显式给出 chrome_identity 时，自动从画像推导匹配档位与 OS。"""
    from config.browser import IMPERSONATE, resolve_chrome_identity, resolve_impersonate

    identity_chrome = (
        identity.get("chrome_identity") if isinstance(identity, dict)
        else getattr(identity, "chrome_identity", None)
    )
    if isinstance(identity_chrome, dict) and identity_chrome:
        merged = dict(configured_chrome)
        merged.update({
            str(key): str(value) for key, value in identity_chrome.items()
            if str(value or "").strip()
        })
        return merged

    if not isinstance(identity_profile, dict) or not identity_profile:
        return configured_chrome

    raw_impersonate = str(
        (identity.get("impersonate") if isinstance(identity, dict) else getattr(identity, "impersonate", ""))
        or identity_profile.get("impersonate")
        or ""
    ).strip()
    family = str(identity_profile.get("browser_family") or "").strip().lower()
    btype = str(identity_profile.get("browser_type") or "").strip().lower()
    if family in {"safari", "firefox"} or btype in {"mac_safari", "ios_safari", "firefox"} or (
        "safari" in raw_impersonate.lower() or raw_impersonate.lower().startswith("firefox")
    ):
        fallback = "firefox144" if (family == "firefox" or btype == "firefox") else "safari18_0"
        return {"impersonate": resolve_impersonate(raw_impersonate or fallback)}

    os_hint = str(
        identity_profile.get("device_os")
        or identity_profile.get("browser_os")
        or identity_profile.get("user_agent_data_platform")
        or ""
    ).strip().lower()
    ua = str(identity_profile.get("user_agent") or "")
    platform_val = str(identity_profile.get("navigator_platform") or "")
    os_name = "Windows" if (os_hint == "windows" or platform_val == "Win32" or "Windows NT" in ua) else "macOS"

    candidate = raw_impersonate
    if not candidate:
        major = str(identity_profile.get("chrome_major") or "").strip()
        if not major:
            match = re.search(r"Chrome/(\d{2,3})\.", ua)
            major = match.group(1) if match else ""
        candidate = f"chrome{major}" if major else IMPERSONATE
    return resolve_chrome_identity(candidate, os_name=os_name)


def apply_common_headers_to_transport(transport: Any, common_headers: dict[str, str]) -> None:
    """将会话共通头写入 wreq Session.headers，防止裸请求泄露内置 macOS/Not-A.Brand 默认头。"""
    existing = getattr(transport, "headers", None)
    if not isinstance(existing, dict):
        return
    for key in list(existing.keys()):
        if str(key).lower() in {
            "user-agent", "accept-language",
            "sec-ch-ua", "sec-ch-ua-mobile", "sec-ch-ua-platform",
            "sec-ch-ua-full-version-list", "sec-ch-ua-platform-version",
            "sec-ch-ua-arch", "sec-ch-ua-bitness", "sec-ch-ua-model",
        }:
            existing.pop(key, None)
    existing.update(common_headers)
