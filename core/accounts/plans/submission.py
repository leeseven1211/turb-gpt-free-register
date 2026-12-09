"""套餐查询的入队材料、批量资格及集合阶段占用。"""
from __future__ import annotations

from collections.abc import Mapping, Sequence


STAGE_BUSY_REASON = "plan_check_busy"
PLAN_CHECK_RULES = (
    ("missing", "not_executable", "account_missing"),
    ("deactivated", "not_executable", "account_deactivated"),
    ("email_missing", "not_executable", "account_email_missing"),
    ("run_busy", "waiting_account", "account_busy"),
    ("registration_busy", "waiting_account", "registration_in_progress"),
    ("token_missing", "not_executable", "access_token_missing"),
)


def bulk_eligibility(account, *, blocker_run_id, registration_busy, settings) -> dict:
    """在名单冻结和实际入队时按同一优先级归类资格。"""
    value = account or {}
    facts = {
        "missing": not account,
        "deactivated": any(str(value.get(key) or "").strip().lower() == "deactivated"
                           for key in ("account_status", "codex_status", "codex_credential_state")),
        "email_missing": not str(value.get("email") or "").strip(),
        "run_busy": blocker_run_id is not None,
        "registration_busy": registration_busy,
        "token_missing": not value.get("access_token") and not settings.get("auto_refresh_at_enabled", True),
    }
    for predicate, status, reason in PLAN_CHECK_RULES:
        if facts[predicate]:
            return {"disposition": status, "reason_code": reason,
                    "blocker_run_id": blocker_run_id if predicate == "run_busy" else None}
    return {"disposition": "ready", "reason_code": None, "blocker_run_id": None}


def operation_data(
    *, countries: Sequence[str], timezone_offset_min: str, proxy_source: str,
    source_job_id: int | None = None,
) -> dict:
    return {
        "countries": list(countries),
        "timezone_offset_min": str(timezone_offset_min or "-"),
        "proxy_source": proxy_source,
        **({"source_job_id": int(source_job_id)} if source_job_id is not None else {}),
    }


def bulk_operation_data(*, parameters: Mapping, snapshot: Mapping) -> dict:
    # 批量使用名单捕获的国家列表。整数 0 代表有效时区偏移。
    return operation_data(
        countries=snapshot.get("countries") or [],
        timezone_offset_min=str(parameters.get("timezone_offset_min", "-")),
        proxy_source="pool",
    )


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


def claim_many(conn, account_ids: Sequence[int], *, queued_at: str, retry: bool = False) -> tuple[set[int], str, dict]:
    """以一次条件更新抢占套餐查询，沿用批量重跑的 HTTP 状态清理。"""
    from core.storage import records
    from core.storage.accounts import stage_claims

    guard, params = stage_claims.stage_claim_guard("plan_check")
    rows = records.patch_rows_where_returning(
        records.ACCOUNTS, changes=queued_changes(queued_at, retry=retry),
        where=f"id=ANY(%s) AND ({guard})", params=(list(account_ids), *params), conn=conn, id_only=True,
    )
    return {int(row["id"]) for row in rows}, STAGE_BUSY_REASON, {}


def claim_retry_fallback(conn, account_id: int, *, queued_at: str) -> tuple[bool, dict]:
    from core.storage.accounts import stage_claims

    return stage_claims.claim_account_stage(account_id, "plan_check", _queued_fields(queued_at), conn=conn), {}


def restore_retry_marker(conn, account_id: int, *, queued_at: str, submitted_at: str) -> None:
    """历史单项兼容重跑以成功提交时刻记录套餐排队。"""
    from core.storage import records

    records.patch_row(records.ACCOUNTS, account_id, changes=queued_changes(submitted_at), conn=conn)
