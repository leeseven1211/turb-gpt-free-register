"""查活与刷新 AT 的批量阶段领取和重试投影写入。"""
from __future__ import annotations

from collections.abc import Sequence


STAGE_BUSY_REASON = "live_check_busy"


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
