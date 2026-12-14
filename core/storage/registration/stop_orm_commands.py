"""注册停止的普通集合写入，复用原事务、schema 与锁顺序。"""

from sqlalchemy import DateTime, cast, exists, literal

from core.storage import postgres
from core.storage.orm import closing_job_access as mapped
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.runtime_access import runtime_session


def ensure_queue_anchors(cur, batch_ids: list[int]) -> None:
    source = mapped.select(
        mapped.Batch.id, literal('registration_job_updated'), literal('registration_jobs'),
        literal('queued'), mapped.func.now(), mapped.func.now(),
    ).where(mapped.any_values(mapped.Batch.id, batch_ids)).order_by(mapped.Batch.id)
    statement = mapped.insert(mapped.Queue).from_select(
        ['batch_id', 'reason', 'source_system', 'status', 'requested_at', 'available_at'], source,
    ).on_conflict_do_nothing(index_elements=[mapped.Queue.batch_id])
    mapped.operation(cur, statement)


def close_orphan_runs(cur, job_ids: list[int], now_iso: str) -> None:
    permit = exists(mapped.select(1).where(
        Permit.execution_key == literal('registration_job:').concat(cast(mapped.Job.id, mapped.Text)),
        Permit.released_at.is_(None),
    ).correlate(mapped.Job))
    completed = cast(literal(now_iso), DateTime(timezone=True))
    statement = mapped.update(mapped.FactRun).values(
        status='stopped', completed_at=completed, heartbeat_at=completed,
        error_code='user.interrupted', error_message=mapped.Job.data['error_message'].astext,
    ).where(
        mapped.any_values(mapped.Job.id, job_ids), mapped.Job.status == 'stopped',
        mapped.FactRun.job_id == mapped.Job.id, mapped.FactRun.attempt_id == mapped.Job.attempt_id,
        mapped.or_(mapped.FactRun.status == 'queued',
                   mapped.and_(mapped.FactRun.status == 'running', ~permit)),
    )
    # 原许可表固定属于业务 schema；不随历史操作投影/结算领域切换。
    with runtime_session(cur.connection, operation_schema=postgres.schema_name(),
                         permit_schema=postgres.schema_name()) as session:
        session.execute(statement, execution_options={'synchronize_session': False})
