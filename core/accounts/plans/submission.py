"""套餐查询受理、入队材料、批量资格及账号占用。"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from . import settings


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


def _numeric_batch_id(value: str | int | None) -> int | None:
    try:
        return int(value) if value is not None and str(value).strip().isdigit() else None
    except (TypeError, ValueError):
        return None


def _native_response(submitted: dict, *, account_id: int, email: str, trigger: str) -> dict:
    accepted = bool(submitted.get("accepted"))
    response = {
        "accepted": accepted,
        "busy": bool(submitted.get("busy")) and not accepted,
        "account_id": account_id,
        "email": email,
        "status": submitted.get("status") or ("queued" if accepted else "failed"),
        "trigger": trigger,
        "task_id": submitted.get("task_id"),
        "run_id": submitted.get("run_id"),
        "reused": bool(submitted.get("reused")),
    }
    if submitted.get("error"):
        response["error"] = submitted["error"]
    return response


def _cancel_unclaimed_native_run(owner, run_id: int | None) -> None:
    if not run_id:
        return
    try:
        from core.storage.operations import runtime as operation_runtime_store

        operation_runtime_store.request_run_cancel(int(run_id), reason="账号套餐查询业务状态已被其他请求占用")
    except Exception:
        owner.logger.exception("[Plan] 取消孤立 durable run 失败: run_id=%s", run_id)


def _submit_native_plan(
    owner, *, account_id: int, email: str, trigger: str, timezone_offset_min: str,
    batch_id: str | None, idempotency_key: str | None,
    account_request_key: str | None = None, source_job_id: int | None = None,
) -> dict:
    owner.register_operation_handlers()
    key = str(idempotency_key or "").strip() or None
    source_id = (
        f"maintenance:plan_check:{account_id}:{key}"
        if key else f"maintenance:plan_check:{account_id}:{owner.uuid.uuid4().hex}"
    )
    registration_trigger, source, countries, snapshot_kwargs = settings.submission_snapshot(owner, trigger)
    return owner.account_task_store.submit_durable_operation(
        task_type="plan_check",
        account_id=account_id,
        email=email,
        trigger=trigger,
        source_system="native_operations",
        source_id=source_id,
        idempotency_key=key,
        **({
            "account_request_key": account_request_key,
            "claim_before_create": lambda conn: owner.db.claim_account_plan_check(
                acc_id=account_id, trigger=trigger, conn=conn,
            ),
        } if account_request_key else {}),
        batch_id=owner._numeric_batch_id(batch_id),
        resource_family="openai_interactive",
        data=({
            "timezone_offset_min": str(timezone_offset_min or "-"),
            "proxy_source": source,
            **({"source_job_id": int(source_job_id)} if source_job_id is not None else {}),
        } if registration_trigger else owner.submission.operation_data(
            countries=countries, timezone_offset_min=timezone_offset_min,
            proxy_source=source, source_job_id=source_job_id,
        )),
        **snapshot_kwargs,
        config_allowlist=owner.PLAN_CONFIG_ALLOWLIST,
        dispatch=True,
    )


def enqueue_account_plan_check(
    owner, *,
    account_id: int,
    email: str,
    access_token: str,
    trigger: str,
    proxy: str | None = None,
    timezone_offset_min: str = "-",
    batch_id: str | None = None,
    idempotency_key: str | None = None,
    account_request_key: str | None = None,
    source_job_id: int | None = None,
) -> dict:
    """Persist a plan check in the native operation queue when available."""
    account_id = int(account_id)
    email = str(email or "").strip()
    trigger = str(trigger or "manual")
    access_token = str(access_token or "").strip()
    if not access_token and (
        str(trigger).startswith("registration")
        or not bool(getattr(owner.proxy_cfg, "PLAN_CHECK_AUTO_REFRESH_AT_ENABLED", True))
    ):
        return {"accepted": False, "busy": False, "error": "账号缺少 access_token"}
    account = owner.db.get_account(account_id)
    if not account:
        return {"accepted": False, "busy": False, "error": "账号不存在"}
    if owner.db.account_is_deactivated(account):
        return {
            "accepted": False,
            "busy": False,
            "deactivated": True,
            "error": "账号已废号，不能查询套餐",
        }
    claimed = False
    key = str(idempotency_key or "").strip() or None
    if not key and not account_request_key:
        if not owner.db.claim_account_plan_check(acc_id=account_id, trigger=trigger):
            return {"accepted": False, "busy": True, "error": "该账号正在查询套餐"}
        claimed = True
    try:
        submitted = owner._submit_native_plan(
            account_id=account_id, email=email, trigger=trigger,
            timezone_offset_min=str(timezone_offset_min or "-"),
            batch_id=batch_id, idempotency_key=key,
            **({"account_request_key": account_request_key} if account_request_key else {}),
            source_job_id=source_job_id,
        )
    except Exception as exc:
        error = f"套餐查询任务持久化失败: {type(exc).__name__}: {str(exc)[:300]}"
        if claimed:
            owner.db.update_account_plan_check(acc_id=account_id, result={"ok": False, "error": error})
        return {"accepted": False, "busy": False, "error": error}
    if not submitted.get("accepted"):
        return owner._native_response(submitted, account_id=account_id, email=email, trigger=trigger)
    if key and not account_request_key and not submitted.get("reused"):
        if not owner.db.claim_account_plan_check(acc_id=account_id, trigger=trigger):
            owner._cancel_unclaimed_native_run(submitted.get("run_id"))
            return {
                "accepted": False, "busy": True, "account_id": account_id,
                "email": email, "task_id": submitted.get("task_id"),
                "run_id": submitted.get("run_id"), "error": "该账号正在查询套餐",
            }
    return owner._native_response(submitted, account_id=account_id, email=email, trigger=trigger)
