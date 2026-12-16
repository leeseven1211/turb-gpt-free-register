"""注册来源同步的短事务、批次锁序与来源版本围栏。"""
from __future__ import annotations

import time

from psycopg.errors import LockNotAvailable
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from core.storage import postgres, records, registration
from core.storage.operations import common, projection_orm as orm
from core.storage.operations.projection_progress import try_project_progress
from core.storage.operations.projection_registration_attempt import _registration_task_type
from core.storage.operations.projection_registration_job import ProjectionChanged
from core.storage.orm.operation_entities import OperationBatch as Batch, OperationTask as Task
from core.storage.orm.registration_entities import RegistrationRun as SourceRun
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import ROW_VERSION
from core.storage.orm.session import orm_session


class _UseFullProjection(Exception):
    """局部路径释放全部事务锁后，重新进入完整同步。"""


def _job(conn, job_id):
    return records.get_row(records.JOBS, job_id, conn=conn, include_version=True)


def _task_key(job):
    return f"{int(job.get('root_job_id') or job['id'])}:{_registration_task_type(job)}"


def _plan(cur, job):
    source = str(job.get('batch_id') or '').strip()
    desired = orm.first(cur, Batch, Batch.source_system == 'registration_batches', Batch.source_id == source,
                        fields=[Batch.id]) if source else None
    task = orm.first(cur, Task, Task.source_system == 'registration_chains', Task.source_id == _task_key(job),
                     fields=[Task.id, Task.batch_id])
    batches = {int(row['id']) for row in [desired] if row}
    if task and task['batch_id']:
        batches.add(int(task['batch_id']))
    return source, _task_key(job), tuple(sorted(batches))


def _ensure_batch(job, lock_queue):
    """首次批次先单独建立锚点，结束事务后才允许写 Task 或 Run。"""
    source = str(job.get('batch_id') or '').strip()
    if not source:
        return
    with common._connect() as conn, conn.cursor() as cur:
        existing = orm.first(cur, Batch, Batch.source_system == 'registration_batches', Batch.source_id == source,
                             fields=[Batch.id])
        if existing:
            return
        kind = _registration_task_type(job)
        statement = insert(Batch).values(
            batch_uuid=common._uuid('batch', f'registration_batches:{source}'),
            source_system='registration_batches', source_id=source,
            batch_type='registration' if kind == 'registration' else 'retry',
            title='注册批次' if kind == 'registration' else '注册补跑批次',
            requested_count=max(0, int(job.get('batch_size') or 1)), created_by='webui',
            created_at=common._legacy_registration_timestamp(job.get('created_at')) or common._now(),
            data=common._decode(common._json({'legacy_batch_id': source, 'workers': job.get('batch_workers')})),
        ).on_conflict_do_nothing(index_elements=[Batch.source_system, Batch.source_id]).returning(Batch.id)
        created = orm.execute_rows(cur, statement)
        if created:
            lock_queue(cur, int(created[0]['id']))


def _account(conn, job):
    account = None
    if job.get('account_id') is not None:
        account = records.get_row(records.ACCOUNTS, int(job['account_id']), conn=conn, include_version=True)
    if account is None and job.get('email'):
        rows = records.list_rows(
            records.ACCOUNTS, where='lower(email)=lower(%s)', params=(str(job['email']),),
            order_by='id DESC', limit=1, conn=conn, include_version=True,
        )
        account = rows[0] if rows else None
    return account


def _locked_source(conn, spec, identity):
    model = record_model(spec)
    statement = select(model, ROW_VERSION).where(model.id == identity).with_for_update(nowait=True)
    with orm_session(conn) as session:
        found = session.execute(statement).first()
        if not found:
            return None
        raw = entity_row(spec, found[0])
        raw['__record_version'] = found[1]
        return records.merge_row(spec, raw)


def _same_source(before, after, *, allow_attempt=None):
    if not after:
        return False
    old, new = dict(before), dict(after)
    old_version, new_version = old.pop('__record_version'), new.pop('__record_version')
    internal_attempt = allow_attempt is not None and old.get('attempt_id') is None and new.get('attempt_id') == allow_attempt
    if internal_attempt:
        new['attempt_id'] = old.get('attempt_id')
    return old == new and (old_version == new_version or internal_attempt)


def _account_key(conn, job, *, lock=False):
    model = record_model(records.ACCOUNTS)
    with orm_session(conn) as session:
        if job.get('account_id') is not None:
            statement = select(model.id, ROW_VERSION).where(model.id == int(job['account_id']))
            if lock:
                statement = statement.with_for_update(nowait=True)
            found = session.execute(statement).first()
            if found:
                return tuple(found)
        if not job.get('email'):
            return None
        statement = select(model.id, ROW_VERSION).where(func.lower(model.email) == str(job['email']).lower())
        statement = statement.order_by(model.id.desc()).limit(1)
        if lock:
            statement = statement.with_for_update(nowait=True)
        found = session.execute(statement).first()
        return tuple(found) if found else None


def _fence(conn, job, account=None, *, allow_attempt=None):
    current = _locked_source(conn, records.JOBS, int(job['id']))
    if not _same_source(job, current, allow_attempt=allow_attempt):
        raise ProjectionChanged('注册来源在投影期间发生变化')
    expected = (int(account['id']), account['__record_version']) if isinstance(account, dict) else account
    if expected != _account_key(conn, job, lock=True):
        raise ProjectionChanged('注册账号来源在投影期间发生变化')


def _try_local(job_id):
    from core.storage.registration import projection_pending as pending

    with common._connect() as conn, conn.cursor() as cur:
        job = _job(conn, job_id)
        items = pending.list_job_pending(conn, job_id) if job else []
        account = _account_key(conn, job) if job else None
        if not job or not try_project_progress(cur, job, items):
            raise _UseFullProjection()
        _fence(conn, job, account)
        pending.ack(conn, [row['id'] for row in items])


def _cause_source(cur, job, *, lock=False):
    if common._status(job.get('status')) not in {'failed', 'request_unknown'}:
        return None
    # 兼容仅安装旧投影表的独立 schema。
    cur.execute('SELECT to_regclass(%s) AS name', (f'{common._schema_name()}.registration_runs',))
    if not cur.fetchone()['name']:
        return None
    statement = select(SourceRun.id, SourceRun.status, SourceRun.result_summary).where(
        SourceRun.job_id == int(job['id']),
    )
    if lock:
        statement = statement.with_for_update(nowait=True)
    rows = orm.execute_rows(cur, statement)
    return rows[0] if rows else None


def _full(job_id, *, lock_queue, upsert_job, enqueue, same_schema):
    with common._connect() as conn, conn.cursor() as cur:
        expected = _job(conn, job_id)
        if not expected:
            return False
        plan = _plan(cur, expected)
        for batch_id in plan[2]:
            lock_queue(cur, batch_id)
        job = _job(conn, job_id)
        if not job or _plan(cur, job) != plan:
            raise ProjectionChanged('注册来源批次或当前任务已变化')
        account = _account(conn, job)
        accounts_by_id = {int(account['id']): account} if account else {}
        accounts_by_email = {str(account.get('email') or '').strip().lower(): account} if account else {}
        items = []
        if same_schema:
            from core.storage.registration import projection_pending as pending
            items = pending.list_job_pending(conn, job_id)
        cause = _cause_source(cur, job)
        task_id = upsert_job(cur, job, accounts_by_id, accounts_by_email, pending=items)
        projected = orm.first(cur, Task, Task.id == int(task_id), fields=[Task.batch_id, Task.attempt_id])
        if projected and projected['batch_id'] and projected['batch_id'] not in plan[2]:
            raise ProjectionChanged('注册任务在投影期间切换批次')
        _fence(conn, job, account, allow_attempt=projected['attempt_id'] if same_schema and projected else None)
        if cause != _cause_source(cur, job, lock=True):
            raise ProjectionChanged('注册原因来源在投影期间发生变化')
        for batch_id in plan[2]:
            enqueue(cur, batch_id, reason='registration_job_updated',
                    source_system='registration_jobs', source_id=str(job_id),
                    source_version=str(max(item['id'] for item in items)) if items else None)
        if same_schema:
            pending.ack(conn, [row['id'] for row in items])
    return True


def sync_registration_job(job_id, *, lock_queue, upsert_job, enqueue, deleted, retry):
    """普通阶段只写当前执行，完整路径每次取锁后重新读取来源。"""
    same_schema = common._schema_name() == postgres.schema_name()
    if same_schema:
        registration.init()
    for attempt in range(6):
        try:
            if same_schema:
                try:
                    _try_local(int(job_id))
                    return
                except _UseFullProjection:
                    pass
            job = records.get_row(records.JOBS, int(job_id), include_version=True)
            if not job:
                deleted([int(job_id)])
                return
            retry(lambda: _ensure_batch(job, lock_queue), operation_name=f'registration_batch:{job_id}')
            found = retry(lambda: _full(int(job_id), lock_queue=lock_queue, upsert_job=upsert_job,
                                       enqueue=enqueue, same_schema=same_schema),
                          operation_name=f'registration_job:{job_id}')
            if not found:
                deleted([int(job_id)])
            return
        except (ProjectionChanged, LockNotAvailable):
            if attempt == 5:
                raise
            time.sleep(0.01 * (attempt + 1))
