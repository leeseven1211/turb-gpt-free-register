"""Codex 授权结果分类与可持久化诊断。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


_ACCOUNT_DEACTIVATED_MARKERS = (
    "account_deactivated",
    "account_deleted",
    "account_banned",
    "账号已废",
    "账号已停用",
    "账号已删除",
    "账号已封禁",
)
_CODEX_FAILURE_DIAGNOSTICS = {
    "codex_consent_unverifiable": {
        "operation": "consent",
        "failure_kind": "next_step_unverifiable",
        "oauth_driver": "protocol",
        "page_path": "/sign-in-with-chatgpt/codex/consent",
    },
    "codex_phone_verification_disabled": {
        "operation": "phone_verification",
        "failure_kind": "phone_verification_disabled",
    },
}
_CODEX_FAILURE_CATEGORIES = {
    "codex_consent_unverifiable": "auth",
    "codex_phone_verification_disabled": "configuration",
}

def _is_confirmed_account_deactivation(result: Mapping[str, Any]) -> bool:
    evidence = " ".join(
        str(result.get(key) or "")
        for key in ("status", "error_code", "error", "reason", "message")
    ).casefold()
    return any(marker.casefold() in evidence for marker in _ACCOUNT_DEACTIVATED_MARKERS)


def _safe_codex_failure_details(result: Mapping[str, Any]) -> dict[str, Any]:
    """只持久化已知原因和固定诊断值，不透传驱动返回的认证上下文。"""
    cause_code = result.get("cause_code")
    if isinstance(cause_code, str) and cause_code in {
        "codex_workspace_missing", "codex_workspace_ambiguous",
        "codex_workspace_mismatch", "codex_workspace_unconfirmed",
    }:
        return {"cause_code": cause_code, "error_category": "auth"}
    if cause_code == "codex_phone_verification_failed":
        from core.codex.phone_errors import safe_phone_diagnostics

        safe: dict[str, Any] = {"cause_code": cause_code}
        if result.get("error_category") == "external":
            safe["error_category"] = "external"
        diagnostics = safe_phone_diagnostics(result.get("auth_diagnostics"))
        if diagnostics:
            safe["auth_diagnostics"] = diagnostics
        return safe
    if not isinstance(cause_code, str) or cause_code not in _CODEX_FAILURE_DIAGNOSTICS:
        return {}
    safe: dict[str, Any] = {"cause_code": cause_code}
    category = _CODEX_FAILURE_CATEGORIES[cause_code]
    if result.get("error_category") == category:
        safe["error_category"] = category
    diagnostics = result.get("auth_diagnostics")
    if isinstance(diagnostics, Mapping):
        allowed = _CODEX_FAILURE_DIAGNOSTICS[cause_code]
        selected = {
            key: expected
            for key, expected in allowed.items()
            if isinstance(diagnostics.get(key), str) and diagnostics.get(key) == expected
        }
        if selected:
            safe["auth_diagnostics"] = selected
    return safe


def classify_codex_operation_result(
    result: Mapping[str, Any],
    *,
    confirmed: bool,
    callback_submitted: bool,
    existing_valid: bool,
) -> tuple[str, str | None, str | None]:
    """Classify the OAuth result before remote-receipt safeguards run.

    A provider can wrap a confirmed account-deactivation response as
    ``attention_required``. Stable deactivation evidence is terminal, while a
    normal callback or pending receipt remains recoverable.
    """
    if confirmed and result.get("ok"):
        return "success", "valid", None
    result_status = str(result.get("status") or "").casefold()
    if result_status == "deactivated" or _is_confirmed_account_deactivation(result):
        return "deactivated", "deactivated", str(result.get("message") or "账号已停用")
    if result_status == "attention_required" or callback_submitted:
        return (
            "attention_required",
            "valid" if existing_valid else "pending_confirmation",
            str(result.get("message") or "远端凭证待确认"),
        )
    return "failed", "valid" if existing_valid else None, str(result.get("message") or "Codex OAuth 失败")
