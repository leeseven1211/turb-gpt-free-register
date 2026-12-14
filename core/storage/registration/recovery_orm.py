"""注册启动恢复和超时收口的有限映射查询，事务仍由原恢复入口持有。"""

from sqlalchemy import DateTime, Interval, cast, func, literal, or_

from core.storage.orm import closing_job_access as mapped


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


def stuck_job_ids(cur, *, seconds: int, limit: int) -> list[dict]:
    job = mapped.Job
    updated = func.coalesce(*(cast(job.data[key].astext, DateTime(timezone=True))
                              for key in ('progress_updated_at', 'started_at', 'created_at')))
    return mapped.registration(cur, mapped.select(job.id).where(
        job.status == 'running', updated < _stale_cutoff(seconds),
    ).order_by(job.id).limit(limit)).fetchall()


def interrupted_job_ids(cur, *, limit: int) -> list[dict]:
    run, job = mapped.FactRun, mapped.Job
    return mapped.registration(cur, mapped.select(run.job_id).join(job, job.id == run.job_id)
        .where(run.status == 'interrupted', run.job_id.is_not(None), job.status.in_(('queued', 'running')))
        .distinct().order_by(run.job_id).limit(limit)).fetchall()
