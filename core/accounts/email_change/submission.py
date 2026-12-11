"""换绑单项和批量受理、资格判断与回执。"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Mapping

from core.accounts.email_change.settings import (
    EMAIL_CHANGE_CONFIG_ALLOWLIST,
    EMAIL_CHANGE_RESOURCE_FAMILY,
    EMAIL_CHANGE_SOURCE_SYSTEM,
    EMAIL_CHANGE_TASK_TYPE,
    _captured_proxy_source,
    _config_snapshot,
)
from core.accounts.email_change import worker
from core.email import provider as email_provider
from core.operations import task_gateway
from core.storage import accounts as db


def _email_change_min_account_age_hours() -> int:
    from config import account as account_config

    try:
        return max(0, min(int(account_config.ACCOUNT_EMAIL_CHANGE_MIN_ACCOUNT_AGE_HOURS or 0), 8760))
    except (TypeError, ValueError):
        return 24


def _account_age_gate_error(account: Mapping[str, Any]) -> str:
    """仅对可解析且明确过新的账号在租用邮箱前拒绝提交。"""
    minimum_hours = _email_change_min_account_age_hours()
    if minimum_hours <= 0:
        return ""
    raw_created_at = account.get("created_at")
    if isinstance(raw_created_at, datetime):
        created_at = raw_created_at
    else:
        try:
            created_at = datetime.fromisoformat(str(raw_created_at or "").strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return ""
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    age_seconds = (datetime.now(timezone.utc) - created_at.astimezone(timezone.utc)).total_seconds()
    if age_seconds >= minimum_hours * 3600:
        return ""
    return f"账号注册时间不足 {minimum_hours} 小时，暂不提交邮箱换绑"


def submit_email_change(
    account_id: int,
    *,
    source: str,
    trigger: str = "manual",
    batch_id: int | None = None,
    batch_ordinal: int | None = None,
    idempotency_key: str | None = None,
    dispatch: bool = True,
) -> dict[str, Any]:
    account = db.get_account(int(account_id))
    if not account:
        return {"accepted": False, "busy": False, "error": "账号不存在"}
    try:
        selected_source = email_provider.validate_email_source(source)
    except ValueError as exc:
        return {"accepted": False, "busy": False, "error": str(exc)}
    age_gate_error = _account_age_gate_error(account)
    if age_gate_error:
        return {"accepted": False, "busy": False, "error": age_gate_error}
    from core.runtime.capabilities import require_email_source

    source_ready, source_reason = require_email_source(selected_source)
    if not source_ready:
        return {
            "accepted": False,
            "busy": False,
            "error": f"邮箱来源 {selected_source} 当前不可用：{source_reason}",
        }
    if not str(account.get("access_token") or "").strip():
        return {"accepted": False, "busy": False, "error": "账号缺少 access_token，请先查活刷新 AT"}
    if str(account.get("email_change_status") or "").strip().lower() in {
        "request_unknown", "attention_required",
    }:
        return {
            "accepted": False,
            "busy": False,
            "reconcile_required": True,
            "error": "上一次邮箱换绑结果待人工核验，禁止盲目重试",
        }
    from config import account as account_config

    if not bool(getattr(account_config, "ACCOUNT_EMAIL_CHANGE_ENABLED", True)):
        return {"accepted": False, "busy": False, "error": "协议邮箱换绑已被配置关闭"}
    worker.register_operation_handlers()
    key = str(idempotency_key or "").strip() or None
    source_id = (
        f"email-change:{int(account_id)}:{key}"
        if key else f"email-change:{int(account_id)}:{uuid.uuid4().hex}"
    )
    acquisition_id = f"email-change:{int(account_id)}:{key or uuid.uuid4().hex}"
    submitted = task_gateway.submit_durable_operation(
        task_type=EMAIL_CHANGE_TASK_TYPE,
        account_id=int(account_id),
        email=str(account.get("email") or "").strip(),
        trigger=str(trigger or "manual"),
        source_system=EMAIL_CHANGE_SOURCE_SYSTEM,
        source_id=source_id,
        idempotency_key=key,
        batch_id=batch_id,
        batch_ordinal=batch_ordinal,
        resource_family=EMAIL_CHANGE_RESOURCE_FAMILY,
        data={
            "email_source": selected_source,
            "proxy_source": _captured_proxy_source(None),
            "remail_acquisition_id": acquisition_id,
        },
        config_snapshot_provider=_config_snapshot,
        config_allowlist=EMAIL_CHANGE_CONFIG_ALLOWLIST,
        dispatch=dispatch,
    )
    submitted["task_type"] = EMAIL_CHANGE_TASK_TYPE
    return submitted


def submit_email_change_bulk(
    account_ids: list[int] | tuple[int, ...],
    *,
    source: str,
    trigger: str = "manual_bulk",
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    """集合预检并原子创建批次；远端换绑仍由原 handler 逐账号执行。"""
    import hashlib

    from config import account as account_config
    from core.runtime.capabilities import require_email_source
    from core.storage.accounts import bulk_submission as account_storage, email_change_submission as storage
    from core.storage.operations import bulk_submission

    ids: list[int] = []
    for raw in account_ids or []:
        try:
            value = int(raw)
        except (TypeError, ValueError):
            continue
        if value not in ids:
            ids.append(value)
    if not ids:
        return {"accepted": False, "error": "account_ids 必须是非空数组"}
    try:
        selected_source = email_provider.validate_email_source(source)
    except ValueError as exc:
        return {"accepted": False, "error": str(exc)}
    request_key = str(idempotency_key or "").strip() or None
    fingerprint = hashlib.sha256(
        json.dumps([ids, selected_source, trigger], separators=(",", ":")).encode(),
    ).hexdigest()
    with account_storage.submission_transaction() as conn:
        identity = hashlib.sha256(request_key.encode()).hexdigest() if request_key else None
        if identity:
            previous = storage.lock_and_read_request(conn, identity)
            if previous is not None:
                if previous["data"].get("request_fingerprint") != fingerprint:
                    raise ValueError("idempotency_key_conflict")
                return previous["data"]["submission_result"]
        accounts = account_storage.lock_accounts(conn, ids)
        active = storage.active_account_ids(conn, ids, EMAIL_CHANGE_RESOURCE_FAMILY)
        ready, source_reason = require_email_source(selected_source)
        enabled = bool(getattr(account_config, "ACCOUNT_EMAIL_CHANGE_ENABLED", True))
        snapshot = _config_snapshot()
        proxy_source = _captured_proxy_source(None)
        batch = bulk_submission.create_batch(
            conn=conn, task_type=EMAIL_CHANGE_TASK_TYPE, requested_count=len(ids),
            trigger=trigger, title="批量协议邮箱换绑",
        )
        specs, skipped = [], []
        for ordinal, account_id in enumerate(ids, 1):
            account = accounts.get(account_id)
            error, busy = "", False
            age_error = _account_age_gate_error(account) if account else ""
            if account is None:
                error = "账号不存在"
            elif age_error:
                error = age_error
            elif not ready:
                error = f"邮箱来源 {selected_source} 当前不可用：{source_reason}"
            elif not str(account.get("access_token") or "").strip():
                error = "账号缺少 access_token，请先查活刷新 AT"
            elif str(account.get("email_change_status") or "").strip().lower() in {
                "request_unknown", "attention_required",
            }:
                error = "上一次邮箱换绑结果待人工核验，禁止盲目重试"
            elif not enabled:
                error = "协议邮箱换绑已被配置关闭"
            elif db.account_is_deactivated(account):
                error = "账号已废号，禁止创建任务"
            elif account_id in active:
                error, busy = "该账号已有排队或运行中的账号操作", True
            if error:
                skipped.append({"id": account_id, "error": error, "busy": busy})
                continue
            key = f"{request_key}:{account_id}" if request_key else None
            specs.append({
                "task_type": EMAIL_CHANGE_TASK_TYPE,
                "account_id": account_id,
                "email": str(account.get("email") or "").strip(),
                "trigger": trigger,
                "source_system": EMAIL_CHANGE_SOURCE_SYSTEM,
                "source_id": f"email-change:{account_id}:{key or uuid.uuid4().hex}",
                "batch_id": int(batch["id"]),
                "batch_ordinal": ordinal,
                "resource_family": EMAIL_CHANGE_RESOURCE_FAMILY,
                "data": {
                    "email_source": selected_source,
                    "proxy_source": proxy_source,
                    "remail_acquisition_id": f"email-change:{account_id}:{key or uuid.uuid4().hex}",
                },
                "config_snapshot": snapshot,
                "config_allowlist": EMAIL_CHANGE_CONFIG_ALLOWLIST,
            })
        started = [
            {**item, "task_type": EMAIL_CHANGE_TASK_TYPE}
            for item in bulk_submission.create_specs(specs, conn=conn)
        ]
        result = {
            "accepted": bool(started),
            "batch_id": int(batch["id"]),
            "batch_uuid": batch["batch_uuid"],
            "started": started,
            "started_count": len(started),
            "skipped": skipped,
            "skipped_count": len(skipped),
        }
        storage.save_result(conn, identity=identity, fingerprint=fingerprint, result=result)
    if any(not item.get("reused") for item in started):
        task_gateway.notify_dispatch()
    return result
