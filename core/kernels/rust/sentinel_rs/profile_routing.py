"""Rust AT 刷新主/副设备槽位路由（不修改严格 replay 与原生改密路径）。"""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def resolve_rust_refresh_route(
    *,
    actual_id: int | None,
    email: str,
    reuse_session: bool,
    cached: dict,
    remembered: dict,
    identity_payload: dict,
    persist_session: bool,
) -> tuple[str | None, dict | None, str, tuple]:
    """按长期档案兼容性和既有缓存决定普通 Rust 刷新的设备 ID、Cookie 与 profile 基准。"""
    resolved = None
    if actual_id and email:
        try:
            from core.accounts.device_profile_service import resolve_account_device_identity

            resolved = resolve_account_device_identity(
                int(actual_id),
                email,
                target_kernel="rust",
                allow_backfill=bool(persist_session),
                touch=False,
            )
        except Exception as exc:
            logger.warning("Rust 刷新：读取设备路由失败，回退现有缓存（type=%s）", type(exc).__name__)
            resolved = None

    cached_cookies = tuple(
        item for item in (cached.get("cookies") or []) if isinstance(item, dict)
    )
    if resolved is not None:
        slot = resolved.get("slot")
        if slot in {"primary", "secondary_rust"}:
            device_id = str(resolved.get("device_id") or "").strip()
            cookies = cached_cookies if (reuse_session and str(cached.get("device_id") or "") == device_id) else ()
            fallback = resolved.get("profile") if isinstance(resolved.get("profile"), dict) else (cached or remembered)
            return slot, fallback, device_id, cookies
        if slot == "secondary_rust_missing":
            incompat_id = str(remembered.get("device_id") or "").strip()
            cached_id = str(cached.get("device_id") or "").strip()
            if reuse_session and cached_id and cached_id != incompat_id:
                return slot, cached, cached_id, cached_cookies
            return slot, None, "", ()

    if reuse_session:
        device_id = str(
            cached.get("device_id") or remembered.get("device_id")
            or identity_payload.get("device_id") or ""
        ).strip()
        cookies = cached_cookies
    else:
        device_id = str(
            identity_payload.get("device_id") or remembered.get("device_id") or ""
        ).strip()
        cookies = ()
    return None, (cached or remembered), device_id, cookies


def record_rust_refresh_profile(
    *,
    slot: str | None,
    actual_id: int | None,
    email: str,
    persist_session: bool,
    device_id: str,
    browser_profile: Any,
) -> None:
    """在普通 Rust 刷新成功后按槽位更新时间戳、写副槽或兼容 remember_session，绝不覆写主档。"""
    if not actual_id or not persist_session:
        return
    from core.accounts.device_profile_service import profile_status
    from core.storage.accounts import device_profiles

    if slot in {"primary", "secondary_rust"}:
        device_profiles.touch_last_used(actual_id, email)
        return
    if slot == "secondary_rust_missing":
        candidate: dict[str, Any] = {
            "device_id": str(device_id or "").strip(),
            "browser_profile": browser_profile if isinstance(browser_profile, dict) else {},
        }
        if isinstance(browser_profile, dict) and browser_profile.get("impersonate"):
            candidate["impersonate"] = str(browser_profile["impersonate"])
        if profile_status(candidate) == "complete":
            device_profiles.save_secondary_profile(actual_id, email, "rust", candidate)
        return
    device_profiles.remember_session(actual_id, email, {
        "device_id": device_id,
        "browser_profile": browser_profile,
    }, origin="refresh_at_rust")
