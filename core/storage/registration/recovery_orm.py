"""注册启动恢复和超时收口的有限映射查询，事务仍由原恢复入口持有。"""

from sqlalchemy import DateTime, Interval, cast, exists, func, literal, or_, tuple_

from core.storage import postgres, records
from core.storage.orm import closing_job_access as mapped
from core.storage.orm.execution_entities import ExecutionPermit
from core.storage.orm.record_statements import ROW_VERSION, patch_values
from core.storage.orm.runtime_access import rows


def interrupted_runs(cur, *, accounts, sources, executions) -> list[dict]:
    run, attempt = mapped.FactRun, mapped.Fact
    conditions = [run.status.in_(('queued', 'running'))]
    if accounts:
        conditions.append(or_(attempt.account_id.is_(None), ~mapped.any_values(attempt.account_id, accounts)))
    if sources:
        conditions.extend((
            ~mapped.any_values(cast(run.id, mapped.Text), sources),
            ~mapped.any_values(func.coalesce(cast(run.job_id, mapped.Text), ''), sources),
        ))
    if executions:
        conditions.append(~mapped.any_values(func.coalesce(run.execution_id, ''), executions))
    statement = mapped.select(*mapped.columns(run)).join(attempt, attempt.id == run.attempt_id)
    return mapped.registration(cur, statement.where(*conditions).order_by(run.id)
                               .with_for_update(of=run)).fetchall()


def _stale_cutoff(seconds: int):
    # make_interval 的秒分量沿用原 SQL；不将秒换成受夏令时影响的天分量。
    return func.now() - func.make_interval(0, 0, 0, 0, 0, 0, seconds, type_=Interval())


def stale_runs(cur, *, seconds: int, completed_at) -> list[dict]:
    run = mapped.FactRun
    return mapped.registration(cur, mapped.update(run).values(
        status='interrupted', completed_at=completed_at, error_code='worker_interrupted',
        error_message='执行进程中断，等待同一 Attempt 恢复',
    ).where(
        run.status == 'running',
        func.coalesce(run.heartbeat_at, run.started_at, run.created_at) < _stale_cutoff(seconds),
    ).returning(run.id, run.attempt_id)).fetchall()


def _permit(execution_id, *, job=None):
    owner = ExecutionPermit.execution_id == execution_id
    if job is not None:
        key = literal('registration_job:').concat(cast(job.id, mapped.Text))
        owner = or_(ExecutionPermit.execution_key == key, owner)
    return exists(mapped.select(1).where(ExecutionPermit.released_at.is_(None), owner))


def _eligible(*, seconds: int | None, lock_run: bool = False):
    """候选和最终更新共用相同条件。已完成的 Run 不能按旧进度判失败。"""
    job, run, attempt = mapped.Job, mapped.FactRun, mapped.Fact
    linked = mapped.select(run.id).where(run.job_id == job.id).correlate(job)
    current = linked.join(attempt, attempt.id == run.attempt_id).where(
        run.attempt_id == job.attempt_id,
        or_(run.execution_id.is_(None), job.execution_id.is_(None), run.execution_id == job.execution_id),
        or_(attempt.active_execution_id.is_(None),
            attempt.active_execution_id == func.coalesce(job.execution_id, run.execution_id)),
        ~_permit(run.execution_id),
    )
    if lock_run:
        # 已有 Run 却未取得锁时不能把它当作无 Run 的历史任务处理。
        current = current.with_for_update(of=[run, attempt], skip_locked=True)
    unowned = ~_permit(job.execution_id, job=job)
    if seconds is None:
        interrupted = current.where(run.status == 'interrupted')
        return job.status.in_(('queued', 'running')), unowned, exists(interrupted)

    cutoff = _stale_cutoff(seconds)
    updated = func.coalesce(*(cast(job.data[key].astext, DateTime(timezone=True))
                              for key in ('progress_updated_at', 'started_at', 'created_at')))
    stale = current.where(
        run.status.in_(('queued', 'running')),
        func.coalesce(run.heartbeat_at, run.started_at, run.created_at) < cutoff,
        # 检查点只更新 Attempt 的心跳，可能早于下一次 Job 进度写入。
        or_(attempt.heartbeat_at.is_(None), attempt.heartbeat_at < cutoff),
    )
    return job.status == 'running', updated < cutoff, unowned, or_(~exists(linked), exists(stale))


def _job_rows(cur, statement):
    # 注册事实与许可都固定在业务 schema，不跟随操作投影的历史独立 schema。
    schema = postgres.schema_name()
    return rows(cur.connection, statement, operation_schema=schema, permit_schema=schema)


def recovery_candidates(cur, *, seconds: int | None, limit: int) -> list[dict]:
    job = mapped.Job
    statement = mapped.select(job.id, ROW_VERSION.label('version')).where(
        *_eligible(seconds=seconds),
    ).order_by(job.id).limit(limit)
    return _job_rows(cur, statement)


def fail_recovery_candidates(cur, candidates, *, seconds: int | None, error: str, completed_at: str) -> list[int]:
    """准入锁之后按 ID 锁定原版本 Job，再在新语句快照下核验 Run 与许可。"""
    job = mapped.Job
    # 秒级进度时间相同也不能忽略新写入。xmin 还覆盖执行身份和状态的往返变化。
    snapshot = mapped.recordset(candidates, bigint='id', text='version')
    versions = mapped.select(snapshot.c.id, snapshot.c.version)
    lock = mapped.select(job.id).where(tuple_(job.id, ROW_VERSION).in_(versions))
    locked = _job_rows(cur, lock.order_by(job.id).with_for_update(of=job, skip_locked=True))
    if not locked:
        return []
    changes = {'status': 'failed', 'completed_at': completed_at, 'error': error, 'error_message': error}
    statement = mapped.update(job).where(
        mapped.any_values(job.id, [row['id'] for row in locked]),
        *_eligible(seconds=seconds, lock_run=True),
    ).values(**patch_values(records.JOBS, job, changes)).returning(job.id)
    return sorted(int(row['id']) for row in _job_rows(cur, statement))
