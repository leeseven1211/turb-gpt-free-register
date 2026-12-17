"""注册来源同步的短事务、批次锁序与来源版本围栏。"""
from __future__ import annotations

import time

from psycopg.errors import LockNotAvailable
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from core.storage import postgres, records, registration
from core.storage.operations import common, projection_orm as orm
from core.storage.operations.projection_progress import _local_change, try_project_progress
from core.storage.operations.projection_registration_attempt import _registration_task_type, registration_cause_summary
from core.storage.operations.projection_registration_job import ProjectionChanged
from core.storage.operations.projection_registration_stable import lock_stable_target, record_refresh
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


def _local_candidate(job, items):
    if (not items or not job.get('attempt_id') or not job.get('job_uuid') or job.get('completed_at')
            or common._status(job.get('status')) not in {'queued', 'running'}):
        return False
    route = max(1, int(job.get('route_attempt_no') or 1))
    return all(_local_change(item, job['id'], route) for item in items)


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


def _write(cur, job, items, *, upsert_job, enqueue, same_schema, batches=(), stable=None):
    from core.storage.registration import projection_pending as pending

    conn = cur.connection
    job_id = int(job['id'])
    account = _account(conn, job)
    accounts_by_id = {int(account['id']): account} if account else {}
    accounts_by_email = {str(account.get('email') or '').strip().lower(): account} if account else {}
    cause = _cause_source(cur, job)
    options = {'stable_batch_id': stable.batch_id} if stable else {}
    task_id = upsert_job(cur, job, accounts_by_id, accounts_by_email, pending=items,
                         cause_summary=registration_cause_summary(cause), **options)
    projected = orm.first(cur, Task, Task.id == int(task_id),
                          fields=[Task.batch_id, Task.attempt_id, Task.last_run_id])
    if not stable and projected and projected['batch_id'] and projected['batch_id'] not in batches:
        raise ProjectionChanged('注册任务在投影期间切换批次')
    _fence(conn, job, account, allow_attempt=projected['attempt_id'] if same_schema and projected else None)
    if cause != _cause_source(cur, job, lock=True):
        raise ProjectionChanged('注册原因来源在投影期间发生变化')
    version = max((item['id'] for item in items), default=None)
    if stable:
        record_refresh(cur, stable, job_id, projected, task_id, version)
    else:
        for batch_id in batches:
            enqueue(cur, batch_id, reason='registration_job_updated',
                    source_system='registration_jobs', source_id=str(job_id),
                    source_version=str(version) if version is not None else None)
    if same_schema:
        pending.ack(conn, [row['id'] for row in items])


def _try_independent(job_id, upsert_job, *, allow_local):
    """无锁预判与实际投影使用同一事务。仅局部路径取锁后失配才回滚重试。"""
    from core.storage.registration import projection_pending as pending

    with common._connect() as conn, conn.cursor() as cur:
        job = _job(conn, job_id)
        if not job:
            return False, None
        items = pending.list_job_pending(conn, job_id)
        if allow_local and _local_candidate(job, items):
            account = _account_key(conn, job)
            if not try_project_progress(cur, job, items):
                raise _UseFullProjection()
            _fence(conn, job, account)
            pending.ack(conn, [row['id'] for row in items])
        else:
            stable = lock_stable_target(cur, job)
            if not stable:
                return False, job
            _write(cur, job, items, upsert_job=upsert_job, enqueue=None, same_schema=True, stable=stable)
        return True, None


def _full(job_id, *, lock_queue, upsert_job, enqueue, same_schema):
    from core.storage.registration import projection_pending as pending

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
        items = pending.list_job_pending(conn, job_id) if same_schema else []
        _write(cur, job, items, upsert_job=upsert_job, enqueue=enqueue, same_schema=same_schema, batches=plan[2])
    return True


def _sync_once(job_id, *, upsert_job, enqueue, lock_queue, same_schema):
    if same_schema:
        try:
            done, job = _try_independent(job_id, upsert_job, allow_local=True)
        except _UseFullProjection:
            done, job = _try_independent(job_id, upsert_job, allow_local=False)
        if done:
            return True
    else:
        job = records.get_row(records.JOBS, job_id, include_version=True)
    if not job:
        return False
    _ensure_batch(job, lock_queue)
    return _full(job_id, lock_queue=lock_queue, upsert_job=upsert_job, enqueue=enqueue, same_schema=same_schema)


def sync_registration_job(job_id, *, lock_queue, upsert_job, enqueue, deleted, retry):
    """独立执行优先。首次建批、历史补录或切换归属先按批次顺序取锁。"""
    same_schema = common._schema_name() == postgres.schema_name()
    if same_schema:
        registration.init()
    for attempt in range(6):
        try:
            found = retry(lambda: _sync_once(int(job_id), upsert_job=upsert_job, enqueue=enqueue,
                                              lock_queue=lock_queue, same_schema=same_schema),
                          operation_name=f'registration_job:{job_id}')
            if not found:
                deleted([int(job_id)])
            return
        except (ProjectionChanged, LockNotAvailable):
            if attempt == 5:
                raise
            time.sleep(0.01 * (attempt + 1))
