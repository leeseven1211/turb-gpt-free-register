"""停止补投影的普通映射读取，兼容历史独立 schema 的基础 Attempt。"""

from sqlalchemy import BigInteger, cast, func, select
from sqlalchemy.dialects.postgresql import JSONB

from core.storage.operations import projection_orm as orm
from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_entities import (
    OperationBatch as Batch, OperationRun as Run, OperationTask as Task,
    RegistrationAttempt as Attempt,
)


def existing_sources(cur, ids: list[str]) -> set[str]:
    rows = orm.rows(cur, Run, Run.source_system == 'registration_jobs',
                    array_member(Run.source_id, ids), fields=[Run.source_id])
    return {row['source_id'] for row in rows}


def attempts_by_root(cur, roots: list[int]) -> dict[int, dict]:
    # 历史独立投影表可能没有 root_job_id；整行 JSON 保留原 a.* 返回范围，
    # 缺失键与旧 to_jsonb(a) 表达式一样返回 NULL，不读取不存在的物理列。
    document = cast(func.to_jsonb(Attempt.__table__.table_valued()), JSONB)
    root = func.coalesce(Attempt.source_root_job_id,
                         cast(func.nullif(document['root_job_id'].astext, ''), BigInteger))
    rows = orm.execute_rows(cur, select(document.label('document'), root.label('resolved_root'))
                            .where(array_member(root, roots)))
    return {int(row['resolved_root']): {**row['document'], 'resolved_root': row['resolved_root']}
            for row in rows}


def batch_ids(cur, sources: list[str]) -> dict[str, int]:
    rows = orm.rows(cur, Batch, Batch.source_system == 'registration_batches',
                    array_member(Batch.source_id, sources), fields=[Batch.id, Batch.source_id])
    return {row['source_id']: row['id'] for row in rows}


def task_ids(cur, uuids: list[str]) -> dict[str, int]:
    rows = orm.rows(cur, Task, array_member(Task.task_uuid, uuids), fields=[Task.id, Task.task_uuid])
    return {row['task_uuid']: row['id'] for row in rows}
