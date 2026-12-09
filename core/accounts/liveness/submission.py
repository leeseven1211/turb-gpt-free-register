"""查活与刷新 AT 的入队材料和集合阶段占用。"""
from __future__ import annotations

from collections.abc import Mapping, Sequence


STAGE_BUSY_REASON = "live_check_busy"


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


def queued_changes(queued_at: str) -> dict:
    return {
        "live_check_status": "queued", "live_check_ok": False, "live_check_trigger": "manual_bulk",
        "live_check_queued_at": queued_at, "live_check_started_at": None, "live_checked_at": None,
        "live_check_error": None, "live_check_http_status": None, "updated_at": queued_at,
    }


def claim_many(conn, account_ids: Sequence[int], *, queued_at: str, retry: bool = False) -> tuple[set[int], str, dict]:
    """以一次条件更新抢占，返回领取结果及对应的 Run 排队时间。"""
    from core.storage import records
    from core.storage.accounts import stage_claims

    guard, params = stage_claims.stage_claim_guard("live_check", require_alive=True)
    rows = records.patch_rows_where_returning(
        records.ACCOUNTS, changes=queued_changes(queued_at),
        where=f"id=ANY(%s) AND ({guard})", params=(list(account_ids), *params), conn=conn, id_only=True,
    )
    return {int(row["id"]) for row in rows}, STAGE_BUSY_REASON, {"live_check_queued_at": queued_at}


def claim_retry_fallback(conn, account_id: int, *, queued_at: str) -> tuple[bool, dict]:
    from core.storage.accounts import stage_claims

    claimed = stage_claims.claim_account_stage(
        account_id, "live_check", queued_changes(queued_at), require_alive=True, conn=conn,
    )
    return claimed, {"live_check_queued_at": queued_at}


def restore_retry_marker(conn, account_id: int, *, queued_at: str, submitted_at: str) -> None:
    """单项兼容重跑会重置投影，在原事务内恢复同一个 Run 的排队时间。"""
    from core.storage import records

    records.patch_row(records.ACCOUNTS, account_id, changes=queued_changes(queued_at), conn=conn)
