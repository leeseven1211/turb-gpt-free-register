"""Codex OAuth token 的生命周期与重新授权状态投影。"""
from __future__ import annotations

import base64
import json
from datetime import datetime, timezone
from typing import Any

from config import codex as _cfg


_REAUTH_ERROR_MARKERS = (
    "account_restored_reauth_required",
    "invalid_grant",
    "invalid refresh token",
    "refresh_token_invalidated",
    "refresh token invalidated",
    "refresh token expired",
    "refresh token revoked",
    "token has been revoked",
    "your session has ended",
    "session has ended",
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_datetime(value: object) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _jwt_exp(access_token: str) -> datetime | None:
    try:
        parts = str(access_token or "").split(".")
        if len(parts) < 2:
            return None
        raw = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(raw.encode("ascii")))
        exp = payload.get("exp")
        if not isinstance(exp, (int, float)):
            return None
        return datetime.fromtimestamp(float(exp), tz=timezone.utc)
    except Exception:
        return None


def oauth_metadata(content: dict[str, Any], *, now: datetime | None = None) -> dict[str, Any]:
    """计算可直接给 WebUI 使用的 OAuth 生命周期状态，不返回任何 token。"""
    current = now or _utc_now()
    expires_at = _parse_datetime(content.get("expired")) or _jwt_exp(
        str(content.get("access_token") or "")
    )
    has_access_token = bool(str(content.get("access_token") or "").strip())
    refreshable = bool(str(content.get("refresh_token") or "").strip())
    seconds_left = int((expires_at - current).total_seconds()) if expires_at else None
    threshold = max(1, int(getattr(_cfg, "CODEX_TOKEN_REFRESH_BEFORE_HOURS", 24) or 24)) * 3600

    if not has_access_token:
        status = "missing"
    elif expires_at is None:
        status = "unknown"
    elif seconds_left <= 0:
        status = "expired"
    elif seconds_left <= threshold:
        status = "expiring"
    else:
        status = "valid"

    return {
        "oauth_status": status,
        "oauth_expires_at": _iso_utc(expires_at) if expires_at else "",
        "oauth_seconds_left": seconds_left,
        "oauth_refreshable": refreshable,
        "oauth_auto_refresh": bool(getattr(_cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True)),
    }


def refresh_error_requires_reauth(error: object) -> bool:
    lowered = str(error or "").strip().lower()
    return bool(lowered and any(marker in lowered for marker in _REAUTH_ERROR_MARKERS))


def sub2api_status_requires_reauth(http_status: object) -> bool:
    """Sub2API 401 表示远端已撤销 OAuth Token，需要重新授权。"""
    try:
        return int(http_status or 0) == 401
    except (TypeError, ValueError):
        return False


def _apply_account_status_override(item: dict[str, Any]) -> dict[str, Any]:
    """已确认废号时，优先展示账号状态。"""
    if str(item.get("oauth_account_status") or "").strip().lower() == "deactivated":
        item["oauth_status"] = "deactivated"
        item["oauth_reauth_required"] = True
    return item
