"""注册检查点推进、待对账结果与事件记录。"""

from __future__ import annotations

import uuid

from core.storage import registration
from core.storage.orm.record_entities import MODELS
from core.storage.orm.registration_entities import (
    RegistrationFact as Attempt, RegistrationEvent as Event, RegistrationRun as Run,
)
from core.storage.registration import orm_facts as orm, projection_pending
from sqlalchemy import case, func, or_, select
from sqlalchemy.dialects.postgresql import insert

_PROJECTED_FIELDS = ('checkpoint', 'remote_identity_state', 'remote_account_state', 'local_account_state', 'target_status')


def _project_changed_attempt(cur, before, updated, *, job_id, run_id, execution_id):
    """重复事件也可能推进目标状态。同一事务通知当前来源，避免重放旧 Job。"""
    current = registration._row(updated) or {}
    changed = {key for key in _PROJECTED_FIELDS if current.get(key) != before.get(key)}
    if not current or not changed:
        return current
    attempt_id = int(before['id'])
    job = MODELS['registration_jobs']
    direct = [int(value) for value in (job_id, current.get('root_job_id'), current.get('source_root_job_id'))
              if value is not None]
    fallback = [job.id.in_(direct)]
    if run_id is not None:
        fallback.append(job.id == select(Run.job_id).where(
            Run.id == int(run_id), Run.attempt_id == attempt_id,
        ).scalar_subquery())
    fields = [job.id]
    execution = str(execution_id or '').strip()
    root = current.get('root_job_id')
    # 只有同代运行中且投影状态未变的检查点可走局部路径。与最新归属同一快照判断，
    # 不在 Attempt 锁内额外锁 Job 或 Run。消费时还要复核目标、状态与来源版本。
    if (changed == {'checkpoint'} and job_id is not None and run_id is not None
            and execution and before.get('active_execution_id') == current.get('active_execution_id') == execution
            and before.get('account_id') == current.get('account_id')
            and root and root == current.get('source_root_job_id')
            and not before.get('terminal_at') and not current.get('completed_at') and not current.get('terminal_at')):
        fields.append(select(Run.id).where(
            job.id == int(job_id), job.attempt_id == attempt_id, job.status == 'running',
            job.job_uuid != '', job.execution_id == execution, func.coalesce(job.root_job_id, job.id) == root,
            job.account_id.is_not_distinct_from(current.get('account_id')),
            Run.id == int(run_id), Run.attempt_id == attempt_id, Run.job_id == job.id,
            Run.status == 'running', Run.execution_id == execution, Run.completed_at.is_(None),
        ).exists().label('metadata'))
    owner = orm.first(
        cur, job, or_(job.attempt_id == attempt_id, job.attempt_id.is_(None) & or_(*fallback)),
        fields=fields, order=(job.id.desc(),), limit=1,
    )
    if owner:
        payload = {'metadata': True} if owner.get('metadata') else {}
        projection_pending.enqueue(cur.connection, 'job', owner['id'], payload)
    return current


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
    statement = insert(Event).values(
        event_uuid=event_key, attempt_id=int(attempt_id), run_id=int(run_id) if run_id is not None else None,
        job_id=int(job_id) if job_id is not None else None, created_at=registration._now(),
        execution_id=str(execution_id or '').strip() or None, checkpoint=checkpoint,
        event_type=str(event_type or 'checkpoint'), level=str(level or 'INFO').upper(),
        message=str(message or '')[:2000] or None, detail=registration._decode(registration._json(detail or {})),
    ).on_conflict_do_nothing(index_elements=[Event.event_uuid]).returning(Event.id)
    with orm.orm_session(cur.connection) as session:
        event_id = session.scalar(statement)
        if event_id is None:
            return
        if job_id is None:
            # 独立执行没有旧任务投影。Run 或根任务的目标映射可以在事实之后建立。
            owner = func.coalesce(Attempt.root_job_id, Attempt.source_root_job_id)
            if run_id is not None:
                owner = func.coalesce(select(Run.job_id).where(Run.id == int(run_id)).scalar_subquery(), owner)
            if session.scalar(select(owner).where(Attempt.id == int(attempt_id))) is None:
                return
        projection_pending.enqueue(session, 'fact', event_id)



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
        # 锁内只读取推进所需字段，完整且脱敏的返回值来自后续 UPDATE RETURNING。
        fields = [Attempt.id, Attempt.active_execution_id, Attempt.account_id, Attempt.completed_at,
                  Attempt.terminal_at, *(getattr(Attempt, key) for key in _PROJECTED_FIELDS)]
        current = orm.first(cur, Attempt, Attempt.id == int(attempt_id), fields=fields, lock=True)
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
            updated = orm.change(cur, Attempt, {
                'updated_at': registration._now(),
                'active_execution_id': func.coalesce(str(execution_id or '').strip() or None, Attempt.active_execution_id),
                'heartbeat_at': registration._now(),
            }, Attempt.id == int(attempt_id), returning=True)
            registration._insert_event(
                cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=target,
                event_type=event_type, level=level, message=message, detail=preserved_detail,
                execution_id=execution_id, event_uuid=event_uuid,
            )
            return registration._row(updated) or {}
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
        updated = orm.change(cur, Attempt, {
            'checkpoint': target, 'remote_identity_state': remote_identity, 'remote_account_state': remote_account,
            'local_account_state': local_state, 'target_status': status, 'updated_at': registration._now(),
            'completed_at': completed_at, 'terminal_at': completed_at,
            'active_execution_id': func.coalesce(str(execution_id or '').strip() or None, Attempt.active_execution_id),
            'heartbeat_at': registration._now(),
        }, Attempt.id == int(attempt_id), returning=True)
        registration._insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=target,
            event_type=event_type, level=level, message=message, detail=detail,
            execution_id=execution_id, event_uuid=event_uuid,
        )
        return _project_changed_attempt(
            cur, current, updated, job_id=job_id, run_id=run_id, execution_id=execution_id,
        )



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
        fields = [Attempt.id, *(getattr(Attempt, key) for key in _PROJECTED_FIELDS)]
        row = orm.first(cur, Attempt, Attempt.id == int(attempt_id), fields=fields, lock=True)
        if row is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        checkpoint = str(row["checkpoint"] or "created")
        required_checkpoint = "password_request_started" if field == "remote_identity_state" else "account_request_started"
        if registration.CHECKPOINT_RANK.get(checkpoint, 0) < registration.CHECKPOINT_RANK[required_checkpoint]:
            raise ValueError(f"{target} 请求未知前必须先写入 {required_checkpoint} checkpoint")
        if field == "remote_identity_state":
            # user/register 的明确成功响应是不可逆事实；后续邮箱验证未知
            # 只影响账号完成状态，不能把已确认的身份重新写成未知。
            updated = orm.change(cur, Attempt, {
                'remote_identity_state': case(
                    (or_(Attempt.remote_identity_state == 'confirmed', identity_response_confirmed is True), 'confirmed'),
                    else_='request_unknown'),
                'remote_account_state': case(
                    (Attempt.remote_account_state != 'confirmed',
                     'request_unknown' if identity_response_confirmed is True else Attempt.remote_account_state),
                    else_=Attempt.remote_account_state),
                'target_status': 'request_unknown', 'updated_at': registration._now(),
            }, Attempt.id == int(attempt_id), returning=True)
        else:
            updated = orm.change(cur, Attempt, {
                field: 'request_unknown', 'target_status': 'request_unknown', 'updated_at': registration._now(),
            }, Attempt.id == int(attempt_id), returning=True)
        registration._insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=checkpoint,
            event_type="request_unknown", level="WARNING", message=message or "远端请求结果未知",
            detail={**(detail or {}), "target": target}, execution_id=execution_id, event_uuid=None,
        )
        return _project_changed_attempt(
            cur, row, updated, job_id=job_id, run_id=run_id, execution_id=execution_id,
        )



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
        return [registration._row(item) for item in orm.rows(
            cur, Event, Event.attempt_id == int(attempt_id), order=(Event.id,), limit=max(1, int(limit)))]
