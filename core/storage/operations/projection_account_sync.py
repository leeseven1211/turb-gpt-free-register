"""旧账号任务取锁后重读，提交前以来源行版本校验本次投影。"""
from __future__ import annotations

import time

from psycopg.errors import DeadlockDetected, LockNotAvailable
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from core.storage import postgres, records, registration
from core.storage.operations import common, projection_orm as orm
from core.storage.orm.legacy_task_entities import LegacyTask, LegacyBatch
from core.storage.orm.operation_entities import OperationBatch as Batch, OperationTask as Task
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import ROW_VERSION
from core.storage.orm.session import orm_session


class _SourceChanged(RuntimeError):
    """来源在目标写入期间更新，释放目标锁后重新读取。"""


def _source(cur, task_id, *, lock=False):
    statement = select(*orm.columns(LegacyTask), ROW_VERSION.label('__record_version')).where(
        LegacyTask.id == task_id,
    )
    if lock:
        statement = statement.with_for_update(nowait=True)
    rows = orm.execute_rows(cur, statement)
    return rows[0] if rows else None


def _plan(cur, task):
    source = str(task.get('batch_id') or '')
    desired = orm.first(cur, Batch, Batch.source_system == 'account_action_batches', Batch.source_id == source,
                        fields=[Batch.id]) if source else None
    current = orm.first(cur, Task, Task.source_system == 'account_action_tasks', Task.source_id == str(task['id']),
                        fields=[Task.batch_id])
    batches = {int(desired['id'])} if desired else set()
    if current and current['batch_id']:
        batches.add(int(current['batch_id']))
    return source, tuple(sorted(batches))


def _ensure_batch(task_id, owner):
    """新批次独立建立锚点，随后完整同步统一从 Queue 开始取锁。"""
    with common._connect() as conn, conn.cursor() as cur:
        task = _source(cur, task_id)
        if not task or not task.get('batch_id'):
            return
        source = str(task['batch_id'])
        batch = orm.first(cur, LegacyBatch, LegacyBatch.id == source)
        if not batch or orm.first(cur, Batch, Batch.source_system == 'account_action_batches', Batch.source_id == source,
                                  fields=[Batch.id]):
            return
        statement = insert(Batch).values(
            batch_uuid=common._uuid('batch', f'account_action_batches:{source}'),
            source_system='account_action_batches', source_id=source, batch_type='account_action',
            title=str(batch.get('action_type') or '账号操作批次'), requested_count=max(0, int(batch.get('total_count') or 0)),
            created_by=str(batch.get('trigger') or 'manual'),
            created_at=common._legacy_account_timestamp(batch.get('created_at')) or common._now(),
            completed_at=common._legacy_account_timestamp(batch.get('completed_at')),
            data={'legacy_action_type': batch.get('action_type')},
        ).on_conflict_do_nothing(index_elements=[Batch.source_system, Batch.source_id]).returning(Batch.id)
        created = orm.execute_rows(cur, statement)
        if created:
            owner._lock_existing_projection_queue(cur, int(created[0]['id']))


def _account(conn, account_id, *, lock=False):
    if account_id is None:
        return None
    model = record_model(records.ACCOUNTS)
    statement = select(model, ROW_VERSION).where(model.id == int(account_id))
    if lock:
        statement = statement.with_for_update(nowait=True)
    with orm_session(conn) as session:
        found = session.execute(statement).first()
        if not found:
            return None
        raw = entity_row(records.ACCOUNTS, found[0])
        raw['__record_version'] = found[1]
        return records.merge_row(records.ACCOUNTS, raw)


def _fence(cur, task, account):
    if task != _source(cur, int(task['id']), lock=True):
        raise _SourceChanged('旧账号任务来源已变化')
    if account != _account(cur.connection, task.get('account_id'), lock=True):
        raise _SourceChanged('旧账号任务的账号来源已变化')


def _project(task_id, owner, diagnostic):
    with common._connect() as conn, conn.cursor() as cur:
        before = _source(cur, task_id)
        if not before:
            return
        plan = _plan(cur, before)
        for batch_id in plan[1]:
            owner._lock_existing_projection_queue(cur, batch_id)
        task = _source(cur, task_id)
        if not task or _plan(cur, task) != plan:
            raise _SourceChanged('旧账号任务批次在等待期间已变化')
        batch_map = {}
        if task.get('batch_id'):
            batch = orm.first(cur, LegacyBatch, LegacyBatch.id == str(task['batch_id']))
            if batch:
                anchor = orm.first(cur, Batch, Batch.source_system == 'account_action_batches',
                                   Batch.source_id == str(task['batch_id']), fields=[Batch.id])
                if not anchor or int(anchor['id']) not in plan[1]:
                    raise _SourceChanged('旧账号任务的新批次尚未建立队列锚点')
                batch_map[str(task['batch_id'])] = owner._upsert_account_batch(cur, batch)
        account = _account(conn, task.get('account_id'))
        accounts = {int(account['id']): account} if account else {}
        source_version = None
        if (common._schema_name() == postgres.schema_name()
                and registration._READY_KEY == f'{postgres.database_url()}::{postgres.schema_name()}'):
            from core.storage.registration import projection_pending

            pending = projection_pending.list_source_pending(conn, 'legacy_task', task_id)
            if pending:
                source_version = str(pending[-1]['id'])
        owner._write_account_projection(cur, task, batch_map, accounts, diagnostic=diagnostic)
        _fence(cur, task, account)
        for batch_id in plan[1]:
            owner._enqueue_batch_projection_cur(cur, batch_id, reason='account_task_updated',
                                                source_system='account_action_tasks', source_id=str(task_id),
                                                source_version=source_version)


def sync_account_task(task_id, *, diagnostic=None):
    from core.storage.operations import projection_account as owner

    for attempt in range(6):
        try:
            _ensure_batch(task_id, owner)
            _project(task_id, owner, diagnostic)
            return
        except (DeadlockDetected, LockNotAvailable, _SourceChanged):
            if attempt == 5:
                raise
            time.sleep(0.01 * (attempt + 1))
