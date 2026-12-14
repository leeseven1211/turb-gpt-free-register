"""套餐排队标记与阶段占用；调用方提供受理事务。"""
from __future__ import annotations

from collections.abc import Sequence

from core.storage import records
from core.storage.accounts import stage_claims


def _queued_fields(queued_at: str) -> dict:
    return {
        "plan_check_status": "queued", "plan_check_trigger": "manual_bulk", "plan_check_queued_at": queued_at,
        "plan_check_started_at": None, "plan_check_deadline_at": None,
        "plan_check_completed_at": None, "plan_check_error": None,
    }


def queued_changes(queued_at: str, *, retry: bool = False) -> dict:
    return {
        **_queued_fields(queued_at), "plan_check_ok": False, "updated_at": queued_at,
        **({"plan_check_http_status": None} if retry else {}),
    }


def claim_many(account_ids: Sequence[int], *, queued_at: str, retry: bool = False, conn) -> set[int]:
    """一次条件更新，仅返回实际抢占成功的账号。"""
    guard, params = stage_claims.stage_claim_guard("plan_check")
    rows = records.patch_rows_where_returning(
        records.ACCOUNTS, changes=queued_changes(queued_at, retry=retry),
        where=f"id=ANY(%s) AND ({guard})", params=(list(account_ids), *params), conn=conn, id_only=True,
    )
    return {int(row["id"]) for row in rows}


def claim_retry_fallback(account_id: int, *, queued_at: str, conn) -> bool:
    return stage_claims.claim_account_stage(account_id, "plan_check", _queued_fields(queued_at), conn=conn)


def restore_retry_marker(account_id: int, *, submitted_at: str, conn) -> None:
    records.patch_row(records.ACCOUNTS, account_id, changes=queued_changes(submitted_at), conn=conn)
