"""注册 Run 的创建、读取与终态写入。"""

from __future__ import annotations

import json
import logging
import uuid
from contextlib import nullcontext
from typing import Any
from core.storage import records as record_store

from core.storage import registration
from core.storage.orm.registration_entities import RegistrationFact as Attempt, RegistrationRun as Run
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm
from sqlalchemy import BigInteger, DateTime, case, cast, extract, func, select


def start_run(
    attempt_id: int,
    *,
    job_id: int | None = None,
    action_type: str = "registration",
    execution_id: str | None = None,
    worker_pid: int | None = None,
    data: dict | None = None,
    initial_status: str = "queued",
    started_at: Any = None,
    completed_at: Any = None,
    error_code: str | None = None,
    error_message: str | None = None,
    result_summary: dict | None = None,
    historical: bool = False,
) -> dict:
    """Start one execution for an existing Attempt; retries add a Run only."""
    return _start_run(
        attempt_id, conn=None, job_id=job_id, action_type=action_type, execution_id=execution_id,
        worker_pid=worker_pid, data=data, initial_status=initial_status, started_at=started_at,
        completed_at=completed_at, error_code=error_code, error_message=error_message,
        result_summary=result_summary, historical=historical,
    )


def _start_run(
    attempt_id: int,
    *,
    conn,
    job_id: int | None = None,
    action_type: str = "registration",
    execution_id: str | None = None,
    worker_pid: int | None = None,
    data: dict | None = None,
    initial_status: str = "queued",
    started_at: Any = None,
    completed_at: Any = None,
    error_code: str | None = None,
    error_message: str | None = None,
    result_summary: dict | None = None,
    historical: bool = False,
) -> dict:
    """新 Job 借用来源事务，旧调用仍独立提交。"""
    status_value = str(initial_status or "queued").strip().lower()
    if status_value not in registration.RUN_STATUSES:
        raise ValueError(f"未知 RegistrationRun 初始状态: {initial_status!r}")
    if status_value in registration.TERMINAL_RUN_STATUSES and completed_at is None:
        completed_at = registration._now()
    registration.init()
    with (registration._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        identity = orm.first(cur, Attempt, Attempt.id == int(attempt_id),
                             fields=[Attempt.id, Attempt.email, Attempt.email_snapshot], lock=True)
        if identity is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        if not historical and status_value in registration.ACTIVE_RUN_STATUSES:
            address = str((identity or {}).get('email') or (identity or {}).get('email_snapshot') or '').strip().lower()
            if address:
                # 与删除/退租串行，只阻止恢复已明确删除的素材，不改变认证步骤。
                record_store.advisory_xact_lock(conn, 'registered-account:' + address)
                from core.storage.email.deletion import pool_deleted
                if pool_deleted(address, conn=conn):
                    raise ValueError('local_email_deleted: 原邮箱已删除，不能继续注册')
        if job_id is not None:
            Job = MODELS["registration_jobs"]
            # 原同值 UPDATE 也会持有 Job 锁；读取时先加锁，避免省掉改写后与删除或换绑交错。
            job = orm.first(cur, Job, Job.id == int(job_id), fields=[Job.id, Job.attempt_id], lock=True)
            if job is None:
                raise LookupError(f"注册任务不存在: {job_id}")
            if job["attempt_id"] is not None and int(job["attempt_id"]) != int(attempt_id):
                raise ValueError("registration_job 已关联其他 Attempt")
            if job["attempt_id"] is None:
                orm.change(cur, Job, {"attempt_id": int(attempt_id)}, Job.id == int(job_id))
            existing_job_run = orm.first(cur, Run, Run.job_id == int(job_id))
            if existing_job_run:
                if historical and status_value in registration.TERMINAL_RUN_STATUSES:
                    # A previous backfill may have created a queued Run for a
                    # job that was already terminal.  Reconcile that one row
                    # in place so repeated --apply remains idempotent.
                    updated = orm.change(cur, Run, {
                        'status': status_value, 'started_at': func.coalesce(Run.started_at, cast(started_at, DateTime(timezone=True))),
                        'completed_at': func.coalesce(cast(completed_at, DateTime(timezone=True)), Run.completed_at), 'heartbeat_at': None,
                        'error_code': func.coalesce(error_code, Run.error_code),
                        'error_message': func.coalesce(error_message, Run.error_message),
                        'data': Run.data.op('||')(registration._decode(registration._json({'legacy_job_status': str(initial_status or '')}))),
                    }, Run.id == int(existing_job_run['id']), returning=True)
                    return registration._row(updated) or {}
                if not historical and str(existing_job_run.get("status") or "") == "queued":
                    now = registration._now()
                    updated = orm.change(cur, Run, {
                        'status': 'running', 'started_at': func.coalesce(Run.started_at, cast(started_at or now, DateTime(timezone=True))),
                        'execution_id': func.coalesce(str(execution_id or '').strip() or None, Run.execution_id),
                        'worker_pid': func.coalesce(int(worker_pid) if worker_pid is not None else None, Run.worker_pid),
                        'heartbeat_at': now,
                    }, Run.id == int(existing_job_run['id']), returning=True)
                    return registration._row(updated) or {}
                return registration._row(existing_job_run) or {}
        active = orm.first(cur, Run, Run.attempt_id == int(attempt_id), Run.status.in_(['queued', 'running']),
                           order=(Run.run_no.desc(),), limit=1)
        if active:
            if not historical:
                return registration._row(active) or {}
            if status_value in registration.ACTIVE_RUN_STATUSES:
                # Historical rows must each have a unique Run.  If two legacy
                # rows claim to be active under one Attempt, preserve both
                # histories and make the later one explicitly interrupted
                # rather than violating the one-active-Run invariant.
                status_value = "interrupted"
                completed_at = completed_at or registration._now()
                error_code = error_code or "legacy_active_run_conflict"
                error_message = error_message or "历史任务与同一 Attempt 的活动 Run 冲突"
            # A historical terminal row is a distinct execution.  Preserve its
            # terminal state and insert a new Run for this job.
        run_no = int(orm.first(cur, Run, Run.attempt_id == int(attempt_id),
                               fields=[(func.coalesce(func.max(Run.run_no), 0) + 1).label('n')])['n'])
        now = registration._now()
        saved = orm.add(cur, Run, {
            'run_uuid': str(uuid.uuid4()), 'attempt_id': int(attempt_id),
            'job_id': int(job_id) if job_id is not None else None, 'run_no': run_no,
            'action_type': str(action_type or 'registration'), 'status': status_value,
            'execution_id': str(execution_id or '').strip() or None,
            'worker_pid': int(worker_pid) if worker_pid is not None else None,
            'heartbeat_at': now if status_value in registration.ACTIVE_RUN_STATUSES else None,
            'started_at': started_at, 'completed_at': completed_at, 'error_code': error_code,
            'error_message': str(error_message or '')[:2000] or None,
            'result_summary': registration._decode(registration._json(result_summary or {})),
            'created_at': now, 'data': registration._decode(registration._json(data or {})),
        })
        return registration._row(saved) or {}



def retry_run(attempt_id: int, **kwargs: Any) -> dict:
    return registration.start_run(attempt_id, **kwargs)



def list_runs(attempt_id: int, *, limit: int = 100) -> list[dict]:
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        return [registration._row(item) for item in orm.rows(
            cur, Run, Run.attempt_id == int(attempt_id), order=(Run.run_no.desc(),), limit=max(1, int(limit)))]



def get_run(run_id: int) -> dict | None:
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        return registration._row(orm.first(cur, Run, Run.id == int(run_id)))



def _notify_run_change(cur, previous, updated):
    """仅投递归属当前 Job 的有效变更。读取来源时不反向等待 Job 写锁。"""
    from core.storage.registration.job_source_writes import queue_job

    if previous.get("job_id") is None or all(
        previous.get(key) == updated.get(key) for key in ("status", "result_summary")
    ):
        return
    Job = MODELS["registration_jobs"]
    current = select(Job.id, Job.execution_id, Attempt.active_execution_id).join(
        Attempt, Attempt.id == Job.attempt_id,
    ).where(Job.id == previous["job_id"], Job.attempt_id == previous["attempt_id"])
    owners = orm.execute_rows(cur, current)
    if not owners:
        return
    identities = {
        value for value in (
            previous.get("execution_id"), owners[0]["execution_id"], owners[0]["active_execution_id"],
        ) if value
    }
    if len(identities) <= 1:
        queue_job(cur.connection, previous["job_id"])


def finish_run(
    run_id: int,
    *,
    status: str,
    error_code: str | None = None,
    error_message: str | None = None,
    result_summary: dict | None = None,
    standalone_diagnostic: dict | None = None,
) -> dict:
    value = str(status or "").strip().lower()
    if value not in registration.RUN_STATUSES:
        raise ValueError(f"未知 RegistrationRun 状态: {status!r}")
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        run = orm.first(cur, Run, Run.id == int(run_id), lock=True)
        if run is None:
            raise LookupError(f"RegistrationRun 不存在: {run_id}")
        completed = registration._now() if value in registration.TERMINAL_RUN_STATUSES else None
        diagnostic_data = "{}"
        if standalone_diagnostic is not None and run.get("job_id") is None and completed is not None:
            from core.operations.diagnostics import normalize_diagnostic, validate_observation

            try:
                source = (result_summary or {}).get("registration_diagnostic_source") or {}
                diagnostic = normalize_diagnostic(
                    context={"task_type": run["action_type"], "attempt_id": run["attempt_id"],
                             "execution_id": run.get("execution_id"), "status": value,
                             "completed_at": completed, "source_token": source.get("digest")},
                    observation=standalone_diagnostic, evidence=[], legacy={},
                )
                diagnostic_data = json.dumps(
                    {"standalone_diagnostic": validate_observation(diagnostic)}, ensure_ascii=False, allow_nan=False,
                )
            except Exception as exc:
                logging.getLogger(__name__).warning("独立注册终态诊断格式化失败：%s", type(exc).__name__)
        # PostgreSQL 时间差取整保持原 duration_ms 的数据库舍入与空值规则。
        duration = Run.duration_ms if completed is None else case(
            (Run.started_at.is_(None), Run.duration_ms),
            else_=cast(func.greatest(0, extract('epoch', completed - Run.started_at) * 1000), BigInteger))
        updated = registration._row(orm.change(cur, Run, {
            'status': value, 'error_code': error_code, 'error_message': str(error_message or '')[:2000] or None,
            'result_summary': registration._decode(registration._json(result_summary or {})),
            'completed_at': completed, 'duration_ms': duration, 'heartbeat_at': registration._now(),
            'data': Run.data.op('||')(registration._decode(diagnostic_data)),
        }, Run.id == int(run_id), returning=True)) or {}
        if value in registration.TERMINAL_RUN_STATUSES:
            execution_id = str(run.get("execution_id") or "").strip()
            if execution_id:
                orm.change(cur, Attempt, {'active_execution_id': None, 'updated_at': completed, 'heartbeat_at': completed},
                           Attempt.id == int(run['attempt_id']), Attempt.active_execution_id == execution_id)
        _notify_run_change(cur, run, updated)
        if value in {"request_unknown", "manual_reconcile"}:
            registration._insert_event(
                cur, attempt_id=int(run["attempt_id"]), run_id=int(run_id), job_id=run.get("job_id"),
                checkpoint="manual_reconcile", event_type=value, level="WARNING",
                message=error_message or value, detail=result_summary, execution_id=run.get("execution_id"), event_uuid=None,
            )
        return updated
