# -*- coding: utf-8 -*-
"""账号阶段原子抢占、状态流转与恢复仓储（plan_check / extract_link / live_check）。"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any, Iterable

from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import (
    _PLAN_CHECK_QUEUE_STALE_SECONDS,
    _PLAN_CHECK_STALE_SECONDS,
    _now,
    _patch_account,
)


def stage_claim_guard(prefix: str, *, require_alive: bool = False) -> tuple[str, list]:
    """构造"未被占用，或占用已超时"的 SQL 判据。

    改造前这段是"读出来判断状态，再写回去"，两个进程会同时读到 idle 然后都以为
    抢到了——`threading.RLock` 只在进程内有效，而 CLI 与 WebUI 是两个进程。
    改成条件 UPDATE 后，判据和写入在同一条语句里，由数据库保证互斥。

    时间戳是 ISO 字符串，字典序即时间序，可以直接比较。缺失、空串或不像时间戳
    的值一律视为已超时——这保留了原实现"解析失败就放行"的语义，否则一行脏数据
    会让这个账号永远无法再被领取。
    """
    now = datetime.now()
    queue_before = (now - timedelta(seconds=_PLAN_CHECK_QUEUE_STALE_SECONDS)).isoformat(timespec="seconds")
    run_before = (now - timedelta(seconds=_PLAN_CHECK_STALE_SECONDS)).isoformat(timespec="seconds")
    status_key = f"{prefix}_status"

    # Promotion is field-specific: the status columns are promoted while the
    # historical queued/started timestamps still live in JSONB. Never infer
    # the storage shape of one field from another field's promotion.
    def storage_expr(key: str) -> str:
        return (
            postgres_store.quote_identifier(key)
            if key in record_store.ACCOUNTS.promoted
            else f"data->>'{key}'"
        )

    status = storage_expr(status_key)
    queued_at = storage_expr(f"{prefix}_queued_at")
    started_at = storage_expr(f"{prefix}_started_at")
    guard = (
        f"(COALESCE({status}, '') NOT IN ('queued', 'running')"
        f" OR ({status} = 'queued' AND (COALESCE({queued_at}, '') !~ '^[0-9]{{4}}-'"
        f"      OR {queued_at} < %s))"
        f" OR ({status} = 'running' AND (COALESCE({started_at}, '') !~ '^[0-9]{{4}}-'"
        f"      OR {started_at} < %s)))"
    )
    params = [queue_before, run_before]
    if prefix == "plan_check":
        deadline = storage_expr("plan_check_deadline_at")
        guard = f"({guard}) AND NOT ({status} = 'running' AND COALESCE({deadline}, '') ~ '^[0-9]{{4}}-' AND {deadline} > %s)"
        params.append(now.isoformat(timespec="seconds"))
    if require_alive:
        guard = f"deactivated = FALSE AND {guard}"
    return guard, params


_stage_claim_guard = stage_claim_guard


def claim_account_stage(acc_id: int, prefix: str, changes: dict, *, require_alive: bool = False, conn=None) -> bool:
    """按阶段锁判据原子占用账号阶段状态。"""
    guard, params = _stage_claim_guard(prefix, require_alive=require_alive)
    return record_store.claim_row(
        record_store.ACCOUNTS, int(acc_id),
        changes=changes, guard=guard, guard_params=params,
        **({"conn": conn} if conn is not None else {}),
    )


_claim_account_stage = claim_account_stage


def mark_account_stage_running(acc_id: int, prefix: str, changes: dict) -> bool:
    """仅当该阶段确实处于 queued/running 时才置为 running。"""
    status_key = f"{prefix}_status"
    status = (
        postgres_store.quote_identifier(status_key)
        if status_key in record_store.ACCOUNTS.promoted
        else f"data->>'{status_key}'"
    )
    return record_store.claim_row(
        record_store.ACCOUNTS, int(acc_id),
        changes=changes,
        guard=f"COALESCE({status}, '') IN ('queued', 'running')",
    )


_mark_account_stage_running = mark_account_stage_running


def claim_account_plan_check(
    acc_id: int | None = None,
    email: str | None = None,
    trigger: str = "manual",
    *,
    conn=None,
) -> bool:
    """原子占用账号的套餐查询；已有未超时查询时返回 False。"""
    if acc_id is None:
        from core.storage.accounts.repository import get_account_by_email

        row = get_account_by_email(email or "")
        if row is None:
            return False
        acc_id = int(row["id"])
    now = _now()
    return _claim_account_stage(acc_id, "plan_check", {
        "plan_check_status": "queued",
        "plan_check_trigger": str(trigger or "manual"),
        "plan_check_queued_at": now,
        "plan_check_started_at": None,
        "plan_check_deadline_at": None,
        "plan_check_completed_at": None,
        "plan_check_error": None,
        "updated_at": now,
    }, conn=conn)


def mark_account_plan_check_running(acc_id: int) -> bool:
    """把已排队的套餐查询标记为执行中。"""
    now = _now()
    return _mark_account_stage_running(acc_id, "plan_check", {
        "plan_check_status": "running",
        "plan_check_started_at": now,
        "plan_check_error": None,
        "updated_at": now,
    })


def recover_interrupted_plan_checks(
    *, excluded_account_ids: Iterable[int] | None = None,
) -> int:
    """服务启动时把上次进程遗留的内存队列状态恢复为可重试失败。"""
    now = _now()
    excluded = sorted({int(item) for item in (excluded_account_ids or ())})
    where = '"plan_check_status" IN (%s, %s)'
    params: list[Any] = ["queued", "running"]
    if excluded:
        where += ' AND "id" <> ALL(%s)'
        params.append(excluded)
    with record_store._connect() as conn:
        recovered_rows = record_store.patch_rows_where_returning(
            record_store.ACCOUNTS,
            changes={
                "plan_check_status": "failed",
                "plan_check_ok": False,
                "plan_check_error": "WebUI 重启导致套餐查询中断，请重新查询",
                "plan_check_completed_at": now,
                "updated_at": now,
            },
            where=where,
            params=params,
            conn=conn,
        )
        from core.storage.accounts.plan_countries import finish_unfinished_countries

        for account in recovered_rows:
            if account.get("plan_check_country_results"):
                finish_unfinished_countries(
                    int(account["id"]),
                    status="failed",
                    error="WebUI 重启导致国家查询中断，请重新查询",
                    conn=conn,
                )
    return len(recovered_rows)


def mark_account_plan_check_skipped(acc_id: int) -> bool:
    """注册驱动不提供套餐查询时，把套餐步骤明确记为 skipped。"""
    row = record_store.get_row(record_store.ACCOUNTS, int(acc_id))
    if row is None:
        return False
    record_store.patch_row(record_store.ACCOUNTS, int(acc_id), {
        "plan_check_status": "skipped",
        "plan_check_ok": None,
        "plan_check_completed_at": _now(),
        "plan_check_error": None,
    })
    return True


def claim_account_extract(acc_id: int, trigger: str = "manual", link_type: str = "pix", *, conn=None) -> bool:
    """原子占用账号提链任务；已有未超时任务时返回 False。"""
    now = _now()
    return _claim_account_stage(acc_id, "extract_link", {
        "extract_link_status": "queued",
        "extract_link_ok": False,
        "extract_link_trigger": str(trigger or "manual"),
        "extract_link_type": str(link_type or "pix").lower(),
        "extract_link_queued_at": now,
        "extract_link_started_at": None,
        "extract_link_completed_at": None,
        "extract_link_error": None,
        "extract_link_message": "已入队",
        "updated_at": now,
    }, **({"conn": conn} if conn is not None else {}))


def mark_account_extract_running(acc_id: int) -> bool:
    """把提链任务标记为运行中。"""
    now = _now()
    return _mark_account_stage_running(acc_id, "extract_link", {
        "extract_link_status": "running",
        "extract_link_started_at": now,
        "extract_link_error": None,
        "extract_link_message": "任务运行中",
        "updated_at": now,
    })


def update_account_extract(acc_id: int, result: dict | None = None, *, conn=None) -> bool:
    """更新账号提链任务结果/进度。"""
    result = result or {}
    if conn is None and record_store.get_row(record_store.ACCOUNTS, int(acc_id)) is None:
        return False
    now = _now()
    status = str(result.get("status") or ("success" if result.get("ok") else "failed"))
    ok = bool(result.get("ok")) and status == "success"
    changes: dict[str, Any] = {
        "extract_link_status": status,
        "extract_link_ok": ok,
        "extract_link_checked_at": result.get("checked_at") or now,
        "extract_link_error": None if ok or status == "running" else result.get("error"),
        "updated_at": now,
    }
    if status in {"success", "failed", "stopped"}:
        changes["extract_link_completed_at"] = now
    for key in ("message", "job_id", "link_type", "cdk_remaining"):
        if result.get(key) is not None:
            changes[f"extract_link_{key}"] = result.get(key)
    payload = result.get("result") if isinstance(result.get("result"), dict) else {}
    if payload:
        changes.update({
            "extract_link_long_url": payload.get("long_url"),
            "extract_link_copy_paste": payload.get("copy_paste"),
            "extract_link_image_url_png": payload.get("image_url_png"),
            "extract_link_image_url_svg": payload.get("image_url_svg"),
            "extract_link_payment_method": payload.get("payment_method"),
            "extract_link_payment_link_type": payload.get("payment_link_type"),
            "extract_link_expires_at": payload.get("expires_at"),
            "extract_link_result_json": json.dumps(payload, ensure_ascii=False),
        })
        if payload.get("cdk_remaining") is not None:
            changes["extract_link_cdk_remaining"] = payload.get("cdk_remaining")
    return _patch_account(int(acc_id), changes, **({"conn": conn} if conn is not None else {}))


def mark_extract_link_type_failed(acc_id: int, link_type: str, error: str | None = None) -> bool:
    """记录某账号已失败的提链类型，后续提炼自动跳过该类型。"""
    normalized = str(link_type or "").strip().lower()
    if not normalized:
        return False
    row = record_store.get_row(record_store.ACCOUNTS, int(acc_id))
    if row is None:
        return False
    failed = row.get("extract_link_failed_types")
    if isinstance(failed, str):
        try:
            failed = json.loads(failed)
        except (TypeError, ValueError):
            failed = []
    if not isinstance(failed, list):
        failed = []
    failed_types = {
        str(item or "").strip().lower()
        for item in failed
        if str(item or "").strip()
    }
    failed_types.add(normalized)
    changes = {
        "extract_link_failed_types": sorted(failed_types),
        "extract_link_last_failed_type": normalized,
        "extract_link_last_failed_at": _now(),
        "updated_at": _now(),
    }
    if error:
        changes["extract_link_last_failed_error"] = str(error)[:500]
    return _patch_account(acc_id, changes)


def recover_interrupted_extract_links(
    *, excluded_account_ids: Iterable[int] | None = None,
) -> int:
    """服务启动时恢复上次进程中断的提链状态。"""
    now = _now()
    excluded = sorted({int(item) for item in (excluded_account_ids or ())})
    where = '"extract_link_status" IN (%s, %s)'
    params: list[Any] = ["queued", "running"]
    if excluded:
        where += ' AND "id" <> ALL(%s)'
        params.append(excluded)
    recovered = record_store.patch_rows_where(
        record_store.ACCOUNTS,
        changes={
            "extract_link_status": "failed",
            "extract_link_ok": False,
            "extract_link_error": "WebUI 重启导致提链任务中断，请重新提链",
            "extract_link_completed_at": now,
            "updated_at": now,
        },
        where=where,
        params=params,
    )
    return recovered


def claim_account_live_check(acc_id: int, trigger: str = "manual", *, conn=None) -> bool:
    """原子占用账号查活任务；已有未超时任务或账号已封时返回 False。"""
    now = _now()
    return _claim_account_stage(acc_id, "live_check", {
        "live_check_status": "queued",
        "live_check_ok": False,
        "live_check_trigger": str(trigger or "manual"),
        "live_check_queued_at": now,
        "live_check_started_at": None,
        "live_checked_at": None,
        "live_check_error": None,
        "live_check_http_status": None,
        "updated_at": now,
    }, require_alive=True, conn=conn)


def recover_interrupted_live_checks(
    *, excluded_account_ids: Iterable[int] | None = None,
) -> int:
    """服务启动时恢复上次进程中断的查活状态，避免 queued/running 卡死。"""
    now = _now()
    excluded = sorted({int(item) for item in (excluded_account_ids or ())})
    where = '"live_check_status" IN (%s, %s)'
    params: list[Any] = ["queued", "running"]
    if excluded:
        where += ' AND "id" <> ALL(%s)'
        params.append(excluded)
    recovered = record_store.patch_rows_where(
        record_store.ACCOUNTS,
        changes={
            "live_check_status": "failed",
            "live_check_ok": False,
            "live_check_error": "WebUI 重启或任务异常中断，请重新查活",
            "live_checked_at": now,
            "updated_at": now,
        },
        where=where,
        params=params,
    )
    return recovered


def mark_account_live_check_running(acc_id: int) -> bool:
    """把账号查活任务标记为运行中。"""
    now = _now()
    return _mark_account_stage_running(acc_id, "live_check", {
        "live_check_status": "running",
        "live_check_started_at": now,
        "live_check_error": None,
        "live_check_http_status": None,
        "updated_at": now,
    })
