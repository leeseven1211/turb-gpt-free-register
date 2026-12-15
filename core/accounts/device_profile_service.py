"""账号长期档案的只读完整性判定与跨内核统一解析。结果与日志不包含档案私密内容。"""
from __future__ import annotations

import logging
import math
import re
from copy import deepcopy
from typing import Any, Literal

logger = logging.getLogger(__name__)
_REQUIRED_FIELDS = (
    "screen_width", "screen_height", "device_pixel_ratio",
    "hardware_concurrency", "device_memory", "js_heap_size_limit",
)
_RUST_SUPPORTED_CHROME_MAJORS = frozenset({"140", "145", "146", "149"})


def profile_status(profile: dict | None) -> Literal["unavailable", "incomplete", "complete"]:
    """只看同份主档案。不可读取也可能是绑定或密钥异常，不能据此推断无行。"""
    if not isinstance(profile, dict):
        return "unavailable"
    device_id = profile.get("device_id")
    fields = profile.get("browser_profile")
    if not isinstance(device_id, str) or not device_id.strip() or not isinstance(fields, dict):
        return "incomplete"
    for key in _REQUIRED_FIELDS:
        value = fields.get(key)
        try:
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                return "incomplete"
        except OverflowError:
            return "incomplete"
    return "complete"


def _chrome_major_from_profile(bp: dict[str, Any], raw_impersonate: str = "") -> str:
    for candidate in (
        raw_impersonate,
        str(bp.get("impersonate") or ""),
        str(bp.get("chrome_major") or ""),
    ):
        text = candidate.strip().lower()
        if not text:
            continue
        match = re.search(r"(?:chrome)?(\d{2,3})", text)
        if match:
            return match.group(1)
    ua = str(bp.get("user_agent") or "")
    match = re.search(r"Chrome/(\d{2,3})\.", ua)
    return match.group(1) if match else ""


def _is_non_chrome_family(bp: dict[str, Any], raw_impersonate: str = "") -> tuple[bool, str]:
    family = str(bp.get("browser_family") or "").strip().lower()
    btype = str(bp.get("browser_type") or "").strip().lower()
    imp = raw_impersonate.strip().lower()
    if family == "safari" or btype in {"mac_safari", "ios_safari"} or "safari" in imp:
        return True, "safari"
    if family == "firefox" or btype == "firefox" or imp.startswith("firefox"):
        return True, "firefox"
    return False, "chrome"


def _detect_os_name(bp: dict[str, Any]) -> str:
    os_val = str(bp.get("device_os") or bp.get("browser_os") or bp.get("user_agent_data_platform") or "").strip().lower()
    if os_val == "windows":
        return "Windows"
    if os_val in {"macos", "mac", "darwin"}:
        return "macOS"
    platform_val = str(bp.get("navigator_platform") or "").strip()
    ua = str(bp.get("user_agent") or "")
    if platform_val == "Win32" or "Windows NT" in ua:
        return "Windows"
    return "macOS"


def is_rust_compatible_profile(profile: dict | None) -> bool:
    """判断主档案是否物理兼容当前 sentinel-rs 能力集（Windows + Chrome 140/145/146/149）。"""
    if profile_status(profile) != "complete":
        return False
    assert isinstance(profile, dict)
    bp = profile["browser_profile"]
    non_chrome, _ = _is_non_chrome_family(bp, str(profile.get("impersonate") or ""))
    if non_chrome:
        return False
    if _detect_os_name(bp) != "Windows":
        return False
    major = _chrome_major_from_profile(bp, str(profile.get("impersonate") or ""))
    return major in _RUST_SUPPORTED_CHROME_MAJORS


def _derive_protocol_chrome_identity(bp: dict[str, Any], raw_impersonate: str = "") -> dict[str, str]:
    from config.browser import IMPERSONATE, resolve_chrome_identity, resolve_impersonate

    non_chrome, family = _is_non_chrome_family(bp, raw_impersonate)
    if non_chrome:
        candidate = raw_impersonate or str(bp.get("impersonate") or "").strip()
        if not candidate:
            candidate = "firefox144" if family == "firefox" else "safari18_0"
        resolved_tls = resolve_impersonate(candidate)
        return {"impersonate": resolved_tls, "browser_family": family}

    os_name = _detect_os_name(bp)
    major = _chrome_major_from_profile(bp, raw_impersonate)
    candidate = raw_impersonate or str(bp.get("impersonate") or "").strip()
    if not candidate:
        candidate = f"chrome{major}" if major else IMPERSONATE
    return resolve_chrome_identity(candidate, os_name=os_name)


def build_protocol_identity(saved: dict | None, *, geo: dict | None = None) -> dict | None:
    """把已核验的完整长期档案转为可直接传入 BrowserSession 的身份包；残缺档返回 None。"""
    if profile_status(saved) != "complete":
        return None
    assert isinstance(saved, dict)
    device_id = str(saved["device_id"]).strip()
    bp = deepcopy(saved["browser_profile"])
    raw_impersonate = str(saved.get("impersonate") or bp.get("impersonate") or "").strip()
    non_chrome, family = _is_non_chrome_family(bp, raw_impersonate)
    chrome_identity = _derive_protocol_chrome_identity(bp, raw_impersonate)

    from config.browser import build_browser_environment

    if non_chrome:
        bp.setdefault("browser_family", family)
        bp["send_client_hints"] = False
        bp["impersonate"] = chrome_identity["impersonate"]
        built = build_browser_environment(geo or {}, base_profile=bp, chrome_identity=chrome_identity)
        built["impersonate"] = chrome_identity["impersonate"]
        built["send_client_hints"] = False
        session_chrome = {"impersonate": chrome_identity["impersonate"]}
    else:
        os_name = _detect_os_name(bp)
        bp["device_os"] = os_name
        bp["browser_os"] = os_name
        # 仅在跨档位（如 Chrome 140/149 -> chrome146）或关键展示字段缺失时由 chrome_identity 兜底；
        # build_profile 会保留与 chrome_identity 同主版本的一致字段。
        built = build_browser_environment(geo or {}, base_profile=bp, chrome_identity=chrome_identity)
        built["impersonate"] = chrome_identity["impersonate"]
        session_chrome = dict(chrome_identity)

    result: dict[str, Any] = {
        "device_id": device_id,
        "browser_profile": built,
        "chrome_identity": session_chrome,
    }
    if isinstance(saved.get("profile_tier"), str):
        result["profile_tier"] = saved["profile_tier"]
    if isinstance(saved.get("source"), str):
        result["source"] = saved["source"]
    return result


def resolve_account_device_identity(
    account_id: int | None,
    email: str | None,
    *,
    target_kernel: Literal["protocol", "rust"] = "protocol",
    allow_backfill: bool = True,
    touch: bool = False,
) -> dict | None:
    """统一读取（及可选显式回填）账号长期设备档案，并按目标内核解析。"""
    normalized_email = str(email or "").strip().lower()
    if not account_id or int(account_id) <= 0 or not normalized_email:
        return None
    aid = int(account_id)

    try:
        from core.storage.accounts import device_profiles

        saved = device_profiles.load_profile(aid, normalized_email)
        if profile_status(saved) != "complete" and allow_backfill:
            from core.storage.accounts.device_profile_backfill import backfill_existing_profile

            backfilled = backfill_existing_profile(aid, normalized_email)
            if profile_status(backfilled) == "complete":
                saved = backfilled
    except Exception as exc:
        logger.warning("账号档案不可用，读取或解析失败，回退默认路径（type=%s）", type(exc).__name__)
        return None

    if profile_status(saved) != "complete":
        return None
    assert isinstance(saved, dict)

    if target_kernel == "rust":
        if is_rust_compatible_profile(saved):
            return {
                "slot": "primary",
                "device_id": str(saved["device_id"]).strip(),
                "profile": saved,
                "profile_tier": saved.get("profile_tier"),
                "source": saved.get("source"),
            }
        slots = saved.get("secondary_profiles")
        rust_slot = slots.get("rust") if isinstance(slots, dict) else None
        if profile_status(rust_slot) == "complete":
            assert isinstance(rust_slot, dict)
            return {
                "slot": "secondary_rust",
                "device_id": str(rust_slot["device_id"]).strip(),
                "profile": rust_slot,
                "profile_tier": saved.get("profile_tier"),
                "source": saved.get("source"),
            }
        return {
            "slot": "secondary_rust_missing",
            "device_id": "",
            "profile": None,
            "profile_tier": saved.get("profile_tier"),
            "source": saved.get("source"),
        }

    identity = build_protocol_identity(saved)
    if identity is None:
        return None
    if touch:
        try:
            from core.storage.accounts import device_profiles

            device_profiles.touch_last_used(aid, normalized_email)
        except Exception as exc:
            logger.warning("更新设备档案使用时间失败（type=%s）", type(exc).__name__)
    return identity


def resolve_email_device_identity(
    email: str | None,
    *,
    allow_backfill: bool = False,
    touch: bool = False,
) -> dict | None:
    """按邮箱定位账号并解析完整 Protocol 身份包，失败脱敏告警并返回 None。"""
    normalized = str(email or "").strip().lower()
    if not normalized:
        return None
    try:
        from core.storage import accounts as db

        account = db.get_account_by_email(normalized) or {}
        aid = int(account.get("id") or 0)
        if aid <= 0:
            return None
        return resolve_account_device_identity(
            aid, normalized, target_kernel="protocol", allow_backfill=allow_backfill, touch=touch,
        )
    except Exception as exc:
        logger.warning("按邮箱解析设备档案失败（type=%s）", type(exc).__name__)
        return None

