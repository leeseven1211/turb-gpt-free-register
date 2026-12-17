"""同批同代的完整注册投影只锁独立执行行，批次汇总由持久请求驱动。"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import aliased

from core.storage.operations import common, projection_orm as orm
from core.storage.operations.projection_registration_attempt import _registration_task_type
from core.storage.operations.projection_registration_job import ProjectionChanged
from core.storage.orm.operation_entities import OperationBatch as Batch, OperationRun as Run, OperationTask as Task
from core.storage.orm.projection_entities import OperationProjectionQueue as Queue
from core.storage.orm.registration_entities import RegistrationFact as Attempt, RegistrationRun as SourceRun


@dataclass(frozen=True)
class StableTarget:
    batch_id: int
    task_id: int
    run_id: int


def _candidate(job, source, root_id, kind):
    """元数据需要修正、归属不全或父子交接中的任务仍走有序的批次锁。"""
    job_id = int(job['id'])
    statement = select(
        Task.batch_id, Task.id.label('task_id'), Task.last_run_id, Task.status,
        Task.root_task_id, Task.parent_task_id, Attempt.active_execution_id, SourceRun.execution_id,
    ).select_from(Attempt).join(
        Task, Task.attempt_id == Attempt.id,
    ).join(
        Run, Run.id == Task.last_run_id,
    ).join(
        SourceRun, SourceRun.attempt_id == Attempt.id,
    ).join(
        Batch, Batch.id == Task.batch_id,
    ).join(
        Queue, Queue.batch_id == Batch.id,
    ).where(
        Attempt.id == int(job['attempt_id']), Attempt.source_root_job_id == root_id,
        Attempt.root_job_id == root_id, SourceRun.job_id == job_id,
        Task.source_system == 'registration_chains', Task.source_id == f'{root_id}:{kind}',
        Task.task_type == kind, Task.status == Run.status, Task.root_task_id.is_not(None),
        Run.task_id == Task.id, Run.source_system == 'registration_jobs', Run.source_id == str(job_id),
        Run.execution_id == str(job['job_uuid']), Run.cancel_requested_at.is_(None),
        Batch.source_system == 'registration_batches', Batch.source_id == source,
        Batch.requested_count >= max(0, int(job.get('batch_size') or 1)),
        Batch.data.contains(common._scrub({'legacy_batch_id': source, 'workers': job.get('batch_workers')})),
    )
    if kind == 'registration':
        statement = statement.where(Task.root_task_id == Task.id)
    else:
        parent = aliased(Task)
        statement = statement.join(parent, parent.id == Task.root_task_id).where(
            Task.parent_task_id == parent.id, parent.source_system == 'registration_chains',
            parent.source_id == f'{root_id}:registration',
        )
    if job.get('parent_job_id') or root_id != job_id:
        statement = statement.where(Batch.batch_type.in_(('registration', 'retry')))
    else:
        statement = statement.where(
            Batch.batch_type == ('registration' if kind == 'registration' else 'retry'),
            Batch.title == ('注册批次' if kind == 'registration' else '注册补跑批次'),
        )
    created = common._legacy_registration_timestamp(job.get('created_at'))
    if created:
        statement = statement.where(Batch.created_at <= created)
    # 只锁 Attempt。Task 和 Run 使用独立语句按顺序取得新快照，不依赖联表锁定顺序。
    return statement.with_for_update(of=Attempt, nowait=True)


def lock_stable_target(cur, job: dict) -> StableTarget | None:
    """未命中时调用方须先退出本事务，绝不持有局部写锁反向等待 Queue。"""
    source = str(job.get('batch_id') or '').strip()
    if not source or not job.get('attempt_id') or not job.get('job_uuid'):
        return None
    job_id = int(job['id'])
    root_id = int(job.get('root_job_id') or job_id)
    kind = _registration_task_type(job)
    rows = orm.execute_rows(cur, _candidate(job, source, root_id, kind))
    if not rows:
        return None
    row = rows[0]
    if len({value for value in (job.get('execution_id'), row['execution_id'], row['active_execution_id']) if value}) > 1:
        return None
    task = select(Task.id).where(
        Task.id == row['task_id'], Task.attempt_id == int(job['attempt_id']),
        Task.batch_id == row['batch_id'], Task.last_run_id == row['last_run_id'], Task.status == row['status'],
        Task.source_system == 'registration_chains', Task.source_id == f'{root_id}:{kind}',
        Task.root_task_id == row['root_task_id'], Task.parent_task_id.is_not_distinct_from(row['parent_task_id']),
        Task.task_type == kind, ~Task.data.has_key('completion_handoff'),
    ).with_for_update(nowait=True)
    if not orm.execute_rows(cur, task):
        return None
    # 有原生 Run 时最后一次投影可能重选当前指针，不能略过旧路径的批次围栏。
    native = aliased(Run)
    run = select(Run.id).where(
        Run.id == row['last_run_id'], Run.task_id == row['task_id'], Run.status == row['status'],
        Run.source_system == 'registration_jobs', Run.source_id == str(job_id),
        Run.execution_id == str(job['job_uuid']), Run.cancel_requested_at.is_(None),
        ~Run.data.has_key('completion_handoff'),
        ~select(native.id).where(native.task_id == row['task_id'],
                                 native.source_system.is_distinct_from('registration_jobs')).exists(),
    ).with_for_update(of=Run, nowait=True)
    if not orm.execute_rows(cur, run):
        return None
    return StableTarget(row['batch_id'], row['task_id'], row['last_run_id'])


def record_refresh(cur, target: StableTarget, job_id, projected, task_id, source_version):
    """只在所属 Task 和 Run 仍为本次执行时保存请求，失败与任务更新一起回滚。"""
    from core.storage.operations.projection_requests import request_refresh

    if (task_id != target.task_id or not projected or projected['batch_id'] != target.batch_id
            or projected['last_run_id'] != target.run_id):
        raise ProjectionChanged('同批投影的当前执行已切换')
    request_refresh(cur, batch_id=target.batch_id, task_id=task_id, job_id=job_id, source_version=source_version)
