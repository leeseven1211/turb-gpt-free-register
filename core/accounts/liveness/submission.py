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
