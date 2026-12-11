"""查活与刷新 AT 的入队材料。"""
from __future__ import annotations

from collections.abc import Mapping

from core.storage.accounts.liveness_submission import (
    STAGE_BUSY_REASON as STAGE_BUSY_REASON,
    claim_many as claim_many,
    claim_retry_fallback as claim_retry_fallback,
    queued_changes as queued_changes,
    restore_retry_marker as restore_retry_marker,
)


# Persist only non-sensitive choices required to execute a native Run.  ATs,
# passwords, cookies, and proxy URLs remain account/client data and are loaded
# on demand after claim.
LIVE_CONFIG_ALLOWLIST = {
    "live_check_driver": "ACCOUNT_LIVE_CHECK_DRIVER",
    "browser_enabled": "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED",
    "refresh_protocol_version": "OPENAI_PROTOCOL_VERSION",
    "refresh_driver": "ACCOUNT_AT_REFRESH_DRIVER",
    "refresh_roxy_debug_enabled": "ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED",
    "live_check_proxy_mode": "ACCOUNT_LIVE_CHECK_PROXY_MODE",
    "refresh_at_proxy_mode": "ACCOUNT_REFRESH_AT_PROXY_MODE",
    "refresh_at_country": "ACCOUNT_AT_REFRESH_COUNTRY",
    "network_retry_limit": "ACCOUNT_AT_REFRESH_NETWORK_RETRIES",
    "network_timeout_seconds": "ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS",
    "roxy_fallback_enabled": "LIVE_CHECK_ROXY_FALLBACK_ENABLED",
    "proxy_retry_limit": "ACCOUNT_ACTION_PROXY_RETRIES",
    "proxy_retry_delay": "ACCOUNT_ACTION_PROXY_RETRY_DELAY",
    "auth_profile_mode": "ACCOUNT_AUTH_PROFILE_MODE",
    "auth_raw_context_enabled": "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED",
    "auth_v2_enabled": "ACCOUNT_AUTH_V2_ENABLED",
}


def has_access_token(account: Mapping) -> bool:
    return bool(str(account.get("access_token") or "").strip())


def driver_for_account(account: Mapping, selected: str, *, bulk: bool = False) -> str:
    """保留单号和批量历史上对邮箱失效账号的驱动选择。"""
    if account.get("email_invalid") is not True or selected in {"browser_roxy", "protocol_v3"}:
        return selected
    if bulk and selected == "rust":
        return selected
    return "protocol_v2"


def operation_data(
    *, force_refresh: bool, driver: str | None, refresh_driver: str | None,
    proxy_source: str | None, explicit_proxy_requested: bool, allow_missing_token: bool = False,
) -> dict:
    return {
        "force_refresh": bool(force_refresh),
        # 用补全认证标记保留范围，避免字段名被统一凭据脱敏规则过滤。
        **({"completion_auth": True} if force_refresh and allow_missing_token else {}),
        "driver": driver,
        "refresh_driver": refresh_driver,
        "proxy_source": proxy_source,
        "explicit_proxy_requested": bool(explicit_proxy_requested),
    }


def _missing_access_token_error(account: dict, *, submission_failed: bool = False) -> dict:
    """构造缺少刷新 AT 时的本地分类回执，不触发注册或远程认证。"""
    imported = str(account.get("email_source") or "").strip().lower() == "manual_import"
    if imported:
        reason = "此账号尚无访问令牌（AT），当前无法在 Turb 刷新。"
        result = {"error_code": "imported_account_missing_access_token", "error": reason}
    else:
        result = {
            "not_registered": True,
            "error": "账号没有现有 access_token，拒绝刷新 AT；请先完成账号注册或执行注册续跑",
        }
    if submission_failed:
        result.pop("not_registered", None)
        result.update(reason=result["error"], submission_failed=True)
    return result


def _numeric_batch_id(value: str | int | None) -> int | None:
    try:
        return int(value) if value is not None and str(value).strip().isdigit() else None
    except (TypeError, ValueError):
        return None


def _native_response(submitted: dict, *, task_type: str, account_id: int, email: str, trigger: str) -> dict:
    accepted = bool(submitted.get("accepted"))
    response = {
        "accepted": accepted,
        # A newly created or idempotently reused item is accepted, not busy.
        # The gateway's busy rejection is the only conflict signal.
        "busy": bool(submitted.get("busy")) and not accepted,
        "account_id": account_id,
        "email": email,
        "status": submitted.get("status") or ("queued" if accepted else "failed"),
        "trigger": trigger,
        "task_type": task_type,
        "task_id": submitted.get("task_id"),
        "run_id": submitted.get("run_id"),
        "source_system": submitted.get("source_system"),
        "source_id": submitted.get("source_id"),
        "reused": bool(submitted.get("reused")),
    }
    if submitted.get("error"):
        response["error"] = submitted["error"]
    return response


def prepare_bulk_refresh(account: Mapping, *, snapshot: dict, availability: dict) -> tuple[str | None, dict]:
    """使用相同驱动完成资格检查和本轮入队，按驱动复用部署检查。"""
    if not has_access_token(account):
        return "access_token_missing", {}

    from core.accounts.liveness import service

    selected = driver_for_account(account, service._resolve_refresh_driver(config_snapshot=snapshot), bulk=True)
    if selected not in availability:
        availability[selected] = service.deployment_unavailable(
            force_refresh=True, driver=selected, config_snapshot=snapshot,
        )
    unavailable = availability[selected]
    if unavailable:
        return unavailable.get("error_code") or "operation_unavailable", {}
    return None, operation_data(
        force_refresh=True, driver=None, refresh_driver=service._refresh_driver_request(selected),
        proxy_source=snapshot.get("refresh_at_proxy_mode") or "", explicit_proxy_requested=False,
    )
