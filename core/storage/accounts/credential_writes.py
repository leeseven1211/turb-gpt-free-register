"""账号密码、二次验证和凭据检查点的写入。"""
from __future__ import annotations

import json
from typing import Callable

from core.storage import records as record_store
from core.storage._common import (
    _locked_row_by_email,
    _now,
)


def _account_extra(row: dict) -> dict:
    raw = row.get("extra_json") or {}
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (TypeError, ValueError):
            raw = {}
    return dict(raw) if isinstance(raw, dict) else {}


def _mutate_account_extra(
    email: str,
    mutate: Callable[[dict, dict], dict | None],
    *,
    sync_totp: bool = False,
) -> bool:
    """Read/modify metadata under one database row lock, including pool sync.

    JSONB merging protects distinct top-level fields but extra_json is itself
    one serialized object. Its read and write must share this transaction to
    preserve another process's password, MFA, or registration checkpoints.
    ``mutate`` only changes in-memory data and must not perform remote I/O.
    """
    with record_store.transaction() as conn:
        row = _locked_row_by_email(conn, record_store.ACCOUNTS, email)
        if row is None:
            return False
        extra = _account_extra(row)
        changes = mutate(row, extra)
        if changes is None:
            return True
        changed = record_store.patch_row(record_store.ACCOUNTS, int(row["id"]), {
            **changes,
            "extra_json": json.dumps(extra, ensure_ascii=False) if extra else None,
            "updated_at": _now(),
        }, conn=conn)
        if sync_totp and "totp_secret" in changes:
            # Keep lock ordering account -> pool, matching insert_account.
            pool = _locked_row_by_email(conn, record_store.OUTLOOK_POOL, email)
            if pool is not None:
                record_store.patch_row(
                    record_store.OUTLOOK_POOL, int(pool["id"]),
                    {"totp_secret": changes["totp_secret"]}, conn=conn,
                )
    return changed


def update_account_login_password(email: str, password: str, *, source: str = "post_registration",
                                  confirmed: bool = False) -> bool:
    """保存账号密码及确认状态；表单已提交时先保留候选。"""
    normalized = str(password or "").strip()
    if not normalized:
        return False

    def mutate(_row, extra):
        extra["account_password"] = normalized
        extra["account_password_state"] = "confirmed" if confirmed else "candidate"
        extra.pop("login_password", None)
        extra.pop("login_password_source", None)
        extra.pop("registration_password", None)
        return {}

    return _mutate_account_extra(email, mutate)


def update_account_email_verification_checkpoint(
    email: str,
    password: str,
    *,
    profile_metadata: dict | None = None,
) -> bool:
    """在行锁内更新待邮箱验证 checkpoint，不触碰已有 access token。"""
    normalized_password = str(password or "").strip()
    if not normalized_password:
        return False
    profile = dict(profile_metadata or {})
    with record_store.transaction() as conn:
        row = _locked_row_by_email(conn, record_store.ACCOUNTS, str(email or "").strip())
        if row is None or str(row.get("access_token") or "").strip():
            return False
        extra = _account_extra(row)
        extra.update({
            "account_password": normalized_password,
            "account_password_state": "candidate",
            "registration_checkpoint": "email_verification_pending",
            "registration_pending_reason": "email_otp_pending",
        })
        if profile:
            binding = extra.get("roxybrowser")
            binding = dict(binding) if isinstance(binding, dict) else {}
            binding.update(profile)
            extra["roxybrowser"] = binding
        record_store.patch_row(
            record_store.ACCOUNTS,
            int(row["id"]),
            {
                "extra_json": json.dumps(extra, ensure_ascii=False),
                "updated_at": _now(),
            },
            conn=conn,
        )
    return True


def update_account_roxy_profile(
    email: str,
    profile_id: str,
    *,
    retained: bool = True,
    mutate_extra: Callable | None = None,
) -> bool:
    """Bind an account to a Roxy Profile without touching credentials."""
    normalized_profile = str(profile_id or "").strip()
    if not normalized_profile:
        return False

    def mutate(_row, extra):
        binding = extra.get("roxybrowser")
        binding = dict(binding) if isinstance(binding, dict) else {}
        binding.update({
            "profile_id": normalized_profile,
            "retained": bool(retained),
        })
        extra["roxybrowser"] = binding
        return {}

    mutate_account_extra = _mutate_account_extra if mutate_extra is None else mutate_extra
    return mutate_account_extra(str(email or "").strip(), mutate)


def update_account_roxy_profile_window_name(
    email: str, window_name: str, *, mutate_extra: Callable | None = None,
) -> bool:
    """Persist a display-only Roxy window name without changing the binding."""
    normalized_name = str(window_name or "").strip()[:200]
    if not normalized_name:
        return False

    def mutate(_row, extra):
        binding = extra.get("roxybrowser")
        binding = dict(binding) if isinstance(binding, dict) else {}
        binding["window_name"] = normalized_name
        extra["roxybrowser"] = binding
        return {}

    mutate_account_extra = _mutate_account_extra if mutate_extra is None else mutate_extra
    return mutate_account_extra(str(email or "").strip(), mutate)


def update_account_password_capability(
    email: str,
    *,
    eligible: bool,
    reason: str | None = None,
    evidence: str | None = None,
) -> bool:
    """Persist the remote capability result without changing credentials."""
    capability = {
        "eligible": bool(eligible),
        "reason": str(reason or "")[:160],
        "checked_at": _now(),
    }
    if evidence:
        capability["evidence"] = str(evidence)[:160]

    def mutate(_row, extra):
        extra["account_password_capability"] = capability
        return {}

    return _mutate_account_extra(email, mutate)


def update_account_totp_secret(
    email: str,
    totp_secret: str,
    *,
    setup_pending: bool | None = None,
) -> bool:
    """只更新账号的 TOTP secret/设置检查点，并同步关联邮箱素材。"""
    secret = str(totp_secret or "").strip()
    if not secret:
        return False

    def mutate(_row, extra):
        if setup_pending is not None:
            if setup_pending:
                extra["totp_setup_pending"] = True
            else:
                extra.pop("totp_setup_pending", None)
                extra.pop("totp_pending_secret", None)
                extra.pop("totp_previous_secret", None)
                extra.pop("totp_rotation_disabled", None)
        return {"totp_secret": secret}

    return _mutate_account_extra(email, mutate, sync_totp=True)


def stage_account_totp_secret(email: str, totp_secret: str) -> bool:
    """Store a replacement TOTP secret without changing the active secret."""
    secret = str(totp_secret or "").strip()
    if not secret:
        return False

    def mutate(_row, extra):
        extra["totp_pending_secret"] = secret
        return {}

    return _mutate_account_extra(email, mutate)


def mark_account_totp_disabled_for_rotation(email: str) -> bool:
    """Record remote MFA disablement while preserving the old secret for audit."""

    def mutate(row, extra):
        old_secret = str(row.get("totp_secret") or "").strip()
        if old_secret:
            extra["totp_previous_secret"] = old_secret
        extra["totp_rotation_disabled"] = True
        return {"totp_secret": None}

    return _mutate_account_extra(email, mutate, sync_totp=True)


def clear_account_totp_pending(email: str) -> bool:
    """Discard an unactivated replacement TOTP secret."""

    def mutate(_row, extra):
        if "totp_pending_secret" not in extra:
            return None
        extra.pop("totp_pending_secret", None)
        return {}

    return _mutate_account_extra(email, mutate)


def update_account_twofa_status(email: str, status: str, message: str) -> bool:
    """更新账号 2FA 结果，并在成功时清除待激活检查点。"""
    normalized = str(status or "").strip().lower() or "failed"

    def mutate(_row, extra):
        extra["twofa"] = {
            "status": normalized,
            "ok": normalized == "success",
            "message": str(message or "")[:300],
        }
        if normalized == "success":
            extra.pop("totp_setup_pending", None)
        return {}

    return _mutate_account_extra(email, mutate)
