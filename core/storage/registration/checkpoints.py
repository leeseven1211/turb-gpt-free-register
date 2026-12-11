"""注册检查点推进、待对账结果与事件记录。"""

from __future__ import annotations

import uuid

from core.storage import registration


def _validate_checkpoint(checkpoint: str) -> str:
    value = str(checkpoint or "").strip().lower()
    if value not in registration.CHECKPOINT_RANK:
        raise ValueError(f"未知注册检查点: {checkpoint!r}")
    return value



def _validate_remote(value: str | None, current: str) -> str:
    if value is None:
        return current
    normalized = str(value).strip().lower()
    if normalized not in registration.REMOTE_STATES:
        raise ValueError(f"未知远端状态: {value!r}")
    return normalized



def _insert_event(
    cur,
    *,
    attempt_id: int,
    run_id: int | None,
    job_id: int | None,
    checkpoint: str,
    event_type: str,
    level: str,
    message: str | None,
    detail: dict | None,
    execution_id: str | None,
    event_uuid: str | None,
) -> None:
    event_key = str(event_uuid or uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"turb-registration-event:{attempt_id}:{run_id or 0}:{checkpoint}:{event_type}:{execution_id or ''}",
    ))
    cur.execute(
        f"""
        INSERT INTO {registration._table('registration_events')} (
            event_uuid, attempt_id, run_id, job_id, created_at, execution_id,
            checkpoint, event_type, level, message, detail
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
        ON CONFLICT (event_uuid) DO NOTHING
        """,
        (event_key, int(attempt_id), int(run_id) if run_id is not None else None,
         int(job_id) if job_id is not None else None, registration._now(), str(execution_id or "").strip() or None,
         checkpoint, str(event_type or "checkpoint"), str(level or "INFO").upper(),
         str(message or "")[:2000] or None, registration._json(detail or {})),
    )



def advance_checkpoint(
    attempt_id: int,
    checkpoint: str,
    *,
    run_id: int | None = None,
    job_id: int | None = None,
    execution_id: str | None = None,
    event_type: str = "checkpoint",
    level: str = "INFO",
    message: str | None = None,
    detail: dict | None = None,
    remote_identity_state: str | None = None,
    remote_account_state: str | None = None,
    local_account_state: str | None = None,
    target_status: str | None = None,
    event_uuid: str | None = None,
) -> dict:
    """Advance one-way and append the audit event in one database transaction."""
    target = registration._validate_checkpoint(checkpoint)
    if local_account_state is not None and local_account_state not in registration.LOCAL_ACCOUNT_STATES:
        raise ValueError(f"未知本地账号状态: {local_account_state!r}")
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        current = registration._row(cur.fetchone())
        if current is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        current_checkpoint = str(current.get("checkpoint") or "created").lower()
        if current_checkpoint not in registration.CHECKPOINT_RANK:
            current_checkpoint = "created"
        if registration.CHECKPOINT_RANK[target] < registration.CHECKPOINT_RANK[current_checkpoint]:
            preserved_detail = dict(detail or {})
            preserved_detail.update({
                "attempt_checkpoint_preserved": current_checkpoint,
                "run_checkpoint": target,
            })
            cur.execute(
                f"""
                UPDATE {registration._table('registration_attempts')}
                   SET updated_at=%s, active_execution_id=COALESCE(%s, active_execution_id), heartbeat_at=%s
                 WHERE id=%s
                """,
                (registration._now(), str(execution_id or "").strip() or None, registration._now(), int(attempt_id)),
            )
            registration._insert_event(
                cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=target,
                event_type=event_type, level=level, message=message, detail=preserved_detail,
                execution_id=execution_id, event_uuid=event_uuid,
            )
            return registration._attempt_from_cursor(cur, int(attempt_id)) or {}
        current_identity = str(current.get("remote_identity_state") or "not_started")
        current_identity = current_identity if current_identity in registration.REMOTE_STATES else "not_started"
        current_account = str(current.get("remote_account_state") or "not_started")
        current_account = current_account if current_account in registration.REMOTE_STATES else "not_started"
        current_local = str(current.get("local_account_state") or "none")
        current_local = current_local if current_local in registration.LOCAL_ACCOUNT_STATES else "none"
        remote_identity = registration._validate_remote(remote_identity_state, current_identity)
        remote_account = registration._validate_remote(remote_account_state, current_account)
        local_state = local_account_state or current_local
        status = target_status
        if status is None:
            status = "completed" if target == "completed" else ("manual_reconcile" if target == "manual_reconcile" else str(current.get("target_status") or "pending"))
        completed_at = registration._now() if target in {"completed", "failed", "manual_reconcile"} else current.get("completed_at")
        cur.execute(
            f"""
            UPDATE {registration._table('registration_attempts')}
            SET checkpoint=%s, remote_identity_state=%s, remote_account_state=%s,
                local_account_state=%s, target_status=%s, updated_at=%s,
                completed_at=%s, terminal_at=%s,
                active_execution_id=COALESCE(%s, active_execution_id), heartbeat_at=%s
            WHERE id=%s
            """,
            (target, remote_identity, remote_account, local_state, status, registration._now(), completed_at,
             completed_at, str(execution_id or "").strip() or None, registration._now(), int(attempt_id)),
        )
        registration._insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=target,
            event_type=event_type, level=level, message=message, detail=detail,
            execution_id=execution_id, event_uuid=event_uuid,
        )
        return registration._attempt_from_cursor(cur, int(attempt_id)) or {}



def mark_request_unknown(
    attempt_id: int,
    *,
    target: str,
    identity_response_confirmed: bool = False,
    run_id: int | None = None,
    job_id: int | None = None,
    execution_id: str | None = None,
    message: str | None = None,
    detail: dict | None = None,
) -> dict:
    """Record an ambiguous remote result without rewinding a checkpoint."""
    field = {"identity": "remote_identity_state", "account": "remote_account_state"}.get(str(target).strip().lower())
    if field is None:
        raise ValueError("target 必须是 identity 或 account")
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT checkpoint FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        row = cur.fetchone()
        if row is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        checkpoint = str(row["checkpoint"] or "created")
        required_checkpoint = "password_request_started" if field == "remote_identity_state" else "account_request_started"
        if registration.CHECKPOINT_RANK.get(checkpoint, 0) < registration.CHECKPOINT_RANK[required_checkpoint]:
            raise ValueError(f"{target} 请求未知前必须先写入 {required_checkpoint} checkpoint")
        if field == "remote_identity_state":
            # user/register 的明确成功响应是不可逆事实；后续邮箱验证未知
            # 只影响账号完成状态，不能把已确认的身份重新写成未知。
            cur.execute(
                f"""
                UPDATE {registration._table('registration_attempts')}
                   SET remote_identity_state=CASE
                           WHEN remote_identity_state='confirmed' OR %s THEN 'confirmed'
                           ELSE 'request_unknown' END,
                       remote_account_state=CASE
                           WHEN %s AND remote_account_state<>'confirmed' THEN 'request_unknown'
                           ELSE remote_account_state END,
                       target_status='request_unknown', updated_at=%s
                 WHERE id=%s
                """,
                (identity_response_confirmed is True, identity_response_confirmed is True, registration._now(), int(attempt_id)),
            )
        else:
            cur.execute(
                f"UPDATE {registration._table('registration_attempts')} SET {field}='request_unknown', target_status='request_unknown', updated_at=%s WHERE id=%s",
                (registration._now(), int(attempt_id)),
            )
        registration._insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=checkpoint,
            event_type="request_unknown", level="WARNING", message=message or "远端请求结果未知",
            detail={**(detail or {}), "target": target}, execution_id=execution_id, event_uuid=None,
        )
        return registration._attempt_from_cursor(cur, int(attempt_id)) or {}



def mark_manual_reconcile(
    attempt_id: int,
    *,
    run_id: int | None = None,
    job_id: int | None = None,
    execution_id: str | None = None,
    message: str | None = None,
    detail: dict | None = None,
) -> dict:
    return registration.advance_checkpoint(
        attempt_id, "manual_reconcile", run_id=run_id, job_id=job_id,
        execution_id=execution_id, event_type="manual_reconcile", level="WARNING",
        message=message or "需要人工对账", detail=detail, target_status="manual_reconcile",
    )



def events(attempt_id: int, *, limit: int = 200) -> list[dict]:
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {registration._table('registration_events')} WHERE attempt_id=%s ORDER BY id LIMIT %s",
            (int(attempt_id), max(1, int(limit))),
        )
        return [registration._row(item) for item in cur.fetchall()]
