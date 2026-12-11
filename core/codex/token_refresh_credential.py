"""Codex Token 刷新的凭证预检、凭证代际更新与保存读回。"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import Any

from config import codex as _cfg
from core.codex.token_refresh_contracts import (
    REAUTH_REQUIRED,
    REQUEST_UNKNOWN,
    TokenRefreshReauthRequiredError,
    TokenRefreshRequestUnknownError,
    _observed_refresh_error,
    _PENDING_MARKER,
    _safe_error,
)
from core.codex.token_refresh_metadata import (
    _apply_account_status_override,
    _iso_utc,
    _jwt_exp,
    oauth_metadata,
    refresh_error_requires_reauth,
    sub2api_status_requires_reauth,
)
from core.storage import codex as db


def decorate_row(row: dict[str, Any]) -> dict[str, Any]:
    """读取凭证内容后为列表行补齐 OAuth 状态；失败时保持列表可用。"""
    item = dict(row)
    if item.get("oauth_status"):
        item["oauth_reauth_required"] = (
            refresh_error_requires_reauth(item.get("oauth_refresh_error"))
            or sub2api_status_requires_reauth(item.get("sub2api_http_status"))
        )
        return _apply_account_status_override(item)
    try:
        text, _ = db.read_codex_credential(str(item.get("filename") or ""))
        content = json.loads(text)
        if not isinstance(content, dict):
            raise ValueError("凭证不是 JSON 对象")
        item.update(oauth_metadata(content))
        item["oauth_reauth_required"] = (
            refresh_error_requires_reauth(item.get("oauth_refresh_error"))
            or sub2api_status_requires_reauth(item.get("sub2api_http_status"))
        )
    except Exception:
        item.update({
            "oauth_status": "unknown",
            "oauth_expires_at": str(item.get("expired") or ""),
            "oauth_seconds_left": None,
            "oauth_refreshable": False,
            "oauth_auto_refresh": bool(getattr(_cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True)),
            "oauth_reauth_required": (
                refresh_error_requires_reauth(item.get("oauth_refresh_error"))
                or sub2api_status_requires_reauth(item.get("sub2api_http_status"))
            ),
        })
    return _apply_account_status_override(item)


def _load_credential(filename: str) -> tuple[dict[str, Any], str, str]:
    try:
        text, actual_filename = db.read_codex_credential(filename)
    except Exception as exc:
        _observed_refresh_error(exc, "codex_refresh_credential_read_failed")
        raise
    try:
        content = json.loads(text)
        if not isinstance(content, dict):
            raise RuntimeError("Codex 凭证不是 JSON 对象")
    except Exception as exc:
        _observed_refresh_error(exc, "codex_refresh_credential_invalid")
        raise
    old_refresh_token = str(content.get("refresh_token") or "").strip()
    if not old_refresh_token:
        error = TokenRefreshReauthRequiredError(
            f"{REAUTH_REQUIRED}: 凭证缺少 refresh_token，只能重新执行 OAuth 授权",
            action_dispatched=False,
            remote_response_received=False,
        )
        raise _observed_refresh_error(error, "codex_refresh_credential_missing")
    return content, actual_filename, old_refresh_token


def _build_updated_credential(
    content: Mapping[str, Any],
    token_response: Mapping[str, Any],
    *,
    utc_now: Callable[[], datetime],
    refreshed_at: datetime | None = None,
) -> tuple[dict[str, Any], bool]:
    """更新一份凭证，供调用方保存及读回核对。"""
    access_token = str(token_response.get("access_token") or "").strip()
    if not access_token:
        raise TokenRefreshRequestUnknownError(
            f"{REQUEST_UNKNOWN}: token endpoint response lacks access_token",
            remote_response_received=True,
        )
    updated = dict(content)
    updated["access_token"] = access_token
    returned_refresh_token = str(token_response.get("refresh_token") or "").strip()
    rotated = bool(returned_refresh_token)
    # OAuth providers are allowed to omit refresh_token when it does not
    # rotate. Retaining the old value is safe; treating omission as failure
    # would discard the only durable credential that can refresh again.
    if rotated:
        updated["refresh_token"] = returned_refresh_token
    refreshed_at = refreshed_at or utc_now()
    updated["last_refresh"] = _iso_utc(refreshed_at)
    expires_in = token_response.get("expires_in")
    try:
        expires_at = refreshed_at + timedelta(seconds=max(1, int(expires_in)))
    except (TypeError, ValueError):
        expires_at = _jwt_exp(access_token)
    updated["expired"] = _iso_utc(expires_at) if expires_at is not None else ""
    if token_response.get("id_token"):
        updated["id_token"] = str(token_response.get("id_token") or "")
    return updated, rotated


def _persist_refreshed_credential(
    actual_filename: str,
    updated: Mapping[str, Any],
    *,
    mark_unknown: Callable[[str, str], None],
    remote_response_received: bool = True,
    clear_refresh_marker: bool = True,
) -> None:
    """收到远端结果后保存一遍凭证，按执行路径读回并处理刷新标记。"""
    try:
        db.write_codex_credential(actual_filename, dict(updated))
    except Exception as exc:
        error = TokenRefreshRequestUnknownError(
            f"{REQUEST_UNKNOWN}: credential writeback failed: {_safe_error(exc)}",
            remote_response_received=remote_response_received,
            credential_persisted=False,
        )
        raise _observed_refresh_error(
            error, "codex_refresh_credential_write_failed", operation="codex_credential_save", saved=False, cause=exc,
        ) from exc
    try:
        persisted_text, _ = db.read_codex_credential(actual_filename)
        persisted = json.loads(persisted_text)
        if not isinstance(persisted, Mapping):
            raise ValueError("credential readback is not an object")
        if (
            str(persisted.get("access_token") or "")
            != str(updated.get("access_token") or "")
            or str(persisted.get("refresh_token") or "")
            != str(updated.get("refresh_token") or "")
        ):
            raise ValueError("credential readback does not match the refreshed pair")
    except Exception as exc:
        # A successful SQL/file write without a verified readback is not a
        # proof that this worker owns the current credential.  Keep the
        # remote intent unresolved so restart recovery cannot send the old
        # refresh token a second time.
        mark_unknown(actual_filename, f"credential readback failed: {_safe_error(exc)}")
        error = TokenRefreshRequestUnknownError(
            f"{REQUEST_UNKNOWN}: credential readback failed: {_safe_error(exc)}",
            remote_response_received=remote_response_received,
            credential_persisted=False,
        )
        raise _observed_refresh_error(
            error, "codex_refresh_credential_readback_failed", operation="codex_credential_readback",
            saved=True, readback=False, cause=exc,
        ) from exc
    if clear_refresh_marker:
        try:
            db.mark_codex_oauth_refresh(actual_filename, error=None)
        except Exception as exc:
            # The access/refresh pair may already be durable. Keep the row fenced
            # from the scheduler so a metadata failure can never trigger another
            # refresh grant.
            mark_unknown(actual_filename, f"refresh metadata writeback failed: {_safe_error(exc)}")
            error = TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: refresh metadata writeback failed: {_safe_error(exc)}",
                remote_response_received=remote_response_received,
                credential_persisted=True,
            )
            raise _observed_refresh_error(
                error, "codex_refresh_marker_write_failed", operation="codex_refresh_marker",
                saved=True, readback=True,
            ) from exc
    else:
        try:
            # The credential repository intentionally rebuilds its projection
            # on every write and therefore clears oauth_refresh_error. Keep a
            # producer fence in place until the gateway has durably finished
            # this Run; otherwise a crash in the tiny post-write window could
            # make the periodic producer submit a second refresh.
            db.mark_codex_oauth_refresh(actual_filename, error=_PENDING_MARKER)
        except Exception as exc:
            mark_unknown(actual_filename, f"refresh pending marker restore failed: {_safe_error(exc)}")
            error = TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: refresh pending marker restore failed: {_safe_error(exc)}",
                remote_response_received=remote_response_received,
                credential_persisted=True,
            )
            raise _observed_refresh_error(
                error, "codex_refresh_marker_write_failed", operation="codex_refresh_marker",
                saved=True, readback=True,
            ) from exc
