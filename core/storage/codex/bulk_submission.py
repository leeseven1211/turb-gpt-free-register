"""Codex 执行任务集合受理与受限事务，连接只在存储层流转。"""
from __future__ import annotations

from contextlib import AbstractContextManager, contextmanager
import uuid
from sqlalchemy import BigInteger, Boolean, Text, and_, cast, column, func, or_, select, update, bindparam, case
from sqlalchemy.dialects.postgresql import JSONB

from core.storage.orm.array_predicates import array_member
from core.storage import records
from core.storage.operations import bulk_retry_projection, common
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.operation_entities import OperationBatch, OperationRun, OperationTask
from core.storage.orm.session import orm_session
from core.storage.orm.operation_commands import operation_session


def credentials(conn, *, filenames=(), emails=()):
    spec = records.CODEX_CREDENTIALS
    model = record_model(spec)
    statement = select(model).where(or_(array_member(model.filename, list(filenames)),
        array_member(func.lower(func.btrim(model.email)), list(emails), Text()))).order_by(
            func.coalesce(model.mtime, model.updated_at).desc(), model.id.desc())
    with orm_session(conn) as session:
        return [records.merge_row(spec, entity_row(spec, row)) for row in session.scalars(statement)]


def accounts(conn, *, account_ids=(), emails=(), for_update=True):
    spec = records.ACCOUNTS
    model = record_model(spec)
    statement = select(model).where(or_(array_member(model.id, list(account_ids)),
        array_member(func.lower(func.btrim(model.email)), list(emails), Text()))).order_by(model.id)
    if for_update:
        statement = statement.with_for_update()
    with orm_session(conn) as session:
        return [records.merge_row(spec, entity_row(spec, row)) for row in session.scalars(statement)]


def active_runs(conn, account_ids):
    run = OperationRun
    statement = select(run.id, run.task_id, run.account_id, run.status).where(
        array_member(run.account_id, list(account_ids)), run.resource_family == 'openai_interactive',
        run.status.in_(list(common._ACTIVE_RUN_STATUSES)),
    )
    with operation_session(conn) as session:
        return {row['account_id']: dict(row) for row in session.execute(statement).mappings()}


def reauthorization_runs(conn, account_ids):
    """停止仅选择原生 Codex 授权任务，不触及其他账号任务或历史来源。"""
    run, task = OperationRun, OperationTask
    statement = select(run.id, run.task_id, run.account_id, run.status).join(task, task.id == run.task_id).where(
        array_member(run.account_id, list(account_ids)), run.resource_family == 'openai_interactive',
        run.status.in_(list(common._ACTIVE_RUN_STATUSES)), task.task_type == 'codex_retry',
        task.source_system == 'native_operations', run.source_system == 'native_operations',
    ).order_by(run.id)
    with operation_session(conn) as session:
        return {row['account_id']: dict(row) for row in session.execute(statement).mappings()}


def project_cancel_requested(conn, stopped):
    if not stopped:
        return
    model = record_model(records.ACCOUNTS)
    source = func.jsonb_to_recordset(bindparam('stopped', stopped, type_=JSONB)).table_valued(
        column('id', BigInteger), column('run_id', BigInteger), column('running', Boolean)).render_derived(name='s', with_types=True)
    statement = update(model).where(model.id == source.c.id, model.codex_active_run_id == source.c.run_id).values(
        codex_execution_status=case((source.c.running, 'cancelling'), else_='empty'),
        codex_active_run_id=case((source.c.running, source.c.run_id), else_=None),
        codex_last_run_status=case((source.c.running, model.codex_last_run_status), else_='cancelled'),
        data=model.data.op('||')(bindparam('cancel_error', {'codex_error': '用户手动停止 Codex 补跑'}, type_=JSONB)),
    ).execution_options(synchronize_session=False)
    with orm_session(conn) as session:
        session.execute(statement)


def refresh_fences(conn, account_ids):
    """与既有 durable producer fence 相同，当前 run 未核验就禁止新 grant。"""
    task, run = OperationTask, OperationRun
    intent = run.data['remote_intent']
    uncertain = and_(run.status.not_in(('success', 'partial_success', 'failed', 'stopped',
        'cancelled', 'interrupted', 'deactivated', 'unsupported', 'attention_required')),
        intent['kind'].astext == 'remote_write',
        func.coalesce(intent['receipt_state'].astext, intent['state'].astext, 'started').not_in(
            ('rejected', 'not_submitted')))
    statement = select(task.account_id).distinct().join(run, run.id == task.last_run_id).where(
        array_member(task.account_id, list(account_ids)), task.task_type == 'codex_token_refresh',
        task.source_system == 'native_operations', or_(task.status == 'attention_required',
            run.status == 'attention_required',
            func.coalesce(run.result_summary['outcome'].astext, '') == 'request_unknown',
            func.coalesce(run.result_summary['reconcile_required'].astext, 'false') == 'true', uncertain))
    with operation_session(conn) as session:
        return set(session.scalars(statement))


def create_batch(conn, task_type, requested_count, trigger, title):
    identity = uuid.uuid4().hex
    with operation_session(conn) as session:
        batch = OperationBatch(batch_uuid=identity, source_system='native_operations', source_id=identity,
            batch_type=task_type, title=title, status='queued', requested_count=requested_count,
            created_by=trigger, data={})
        session.add(batch)
        session.flush()
        return {'id': batch.id, 'batch_uuid': batch.batch_uuid}


def create_tasks(conn, specs, batch_id):
    from core.storage.operations.bulk_submission import create_specs
    enriched = []
    for ordinal, spec in enumerate(specs, 1):
        item = dict(spec)
        item["batch_id"] = batch_id
        item["batch_ordinal"] = ordinal
        enriched.append(item)
    return create_specs(enriched, conn=conn)


def existing_refresh_tasks(conn, source_ids):
    if not source_ids:
        return {}
    task, run, batch = OperationTask, OperationRun, OperationBatch
    statement = select(task.source_id, task.id.label('task_id'), task.account_id,
        task.email_snapshot.label('email'), task.batch_id, task.data,
        run.id.label('run_id'), run.status, batch.batch_uuid).join(
            run, run.id == task.last_run_id).outerjoin(batch, batch.id == task.batch_id).where(
                task.source_system == 'native_operations', task.task_type == 'codex_token_refresh',
                array_member(task.source_id, list(source_ids)))
    with operation_session(conn) as session:
        return {row['source_id']: dict(row) for row in session.execute(statement).mappings()}


def project_queued(conn, rows):
    values = [{"account_id": row["account_id"], "run_id": row["run_id"]} for row in rows if not row["reused"]]
    if not values:
        return
    model = record_model(records.ACCOUNTS)
    source = func.jsonb_to_recordset(bindparam('queued', values, type_=JSONB)).table_valued(
        column('account_id', BigInteger), column('run_id', BigInteger)).render_derived(name='s', with_types=True)
    status = case((model.codex_credential_state == 'valid', 'success'),
        (model.codex_credential_state == 'pending_confirmation', 'pending_confirmation'),
        (model.codex_credential_state == 'deactivated', 'deactivated'), (model.codex_status == 'success', model.codex_status),
        else_='retrying')
    statement = update(model).where(model.id == source.c.account_id).values(codex_execution_status='queued',
        codex_active_run_id=source.c.run_id, codex_status=status, updated_at=cast(func.current_timestamp(), Text)).execution_options(
            synchronize_session=False)
    with orm_session(conn) as session:
        session.execute(statement)


def finish_batch(conn, batch_id, skipped, accepted):
    batch = OperationBatch
    statement = update(batch).where(batch.id == batch_id).values(
        skipped_count=len(skipped), data=batch.data.op('||')(bindparam('skipped',
            {'skipped': skipped, 'skipped_count': len(skipped)}, type_=JSONB)),
        status=case((bool(accepted), batch.status), else_='failed'),
    ).execution_options(synchronize_session=False)
    with operation_session(conn) as session:
        session.execute(statement)
    if accepted or skipped:
        with conn.cursor() as cur:
            bulk_retry_projection.refresh_batches_many(cur, [batch_id])


class SubmissionBatch:
    """只提供 Codex 集合受理与取消能力，同批操作复用原事务。"""

    def __init__(self, connection):
        self.__handle = connection

    @property
    def __connection(self):
        if self.__handle is None:
            raise RuntimeError("Codex 受理工作单元已退出")
        return self.__handle

    def _close(self):
        self.__handle = None

    def credentials(self, *, filenames=(), emails=()):
        return credentials(self.__connection, filenames=filenames, emails=emails)

    def accounts(self, *, account_ids=(), emails=(), for_update=True):
        return accounts(self.__connection, account_ids=account_ids, emails=emails, for_update=for_update)

    def active_runs(self, account_ids):
        return active_runs(self.__connection, account_ids)

    def refresh_fences(self, account_ids):
        return refresh_fences(self.__connection, account_ids)

    def existing_refresh_tasks(self, source_ids):
        return existing_refresh_tasks(self.__connection, source_ids)

    def create_batch(self, task_type, requested_count, trigger, title):
        return create_batch(self.__connection, task_type, requested_count, trigger, title)

    def create_tasks(self, specs, batch_id):
        return create_tasks(self.__connection, specs, batch_id)

    def project_queued(self, rows):
        return project_queued(self.__connection, rows)

    def finish_batch(self, batch_id, skipped, accepted):
        return finish_batch(self.__connection, batch_id, skipped, accepted)

    def reauthorization_runs(self, account_ids):
        return reauthorization_runs(self.__connection, account_ids)

    def cancel_runs(self, requests):
        from core.storage.operations import cancellation
        return cancellation.cancel_runs_many(self.__connection, requests)

    def project_cancel_requested(self, stopped):
        return project_cancel_requested(self.__connection, stopped)


@contextmanager
def _batch_scope(*, initialize_operations):
    records.init()
    if initialize_operations:
        from core.storage.operations import schema
        schema.init_operation_schema()
    with records.transaction() as connection:
        batch = SubmissionBatch(connection)
        try:
            yield batch
        finally:
            batch._close()


def submission_scope() -> AbstractContextManager[SubmissionBatch]:
    """成功退出后提交 Task、Run、批次与账号投影；异常全部回滚。"""
    return _batch_scope(initialize_operations=True)


def cancellation_scope() -> AbstractContextManager[SubmissionBatch]:
    """沿用取消入口仅初始化账号存储的事务边界。"""
    return _batch_scope(initialize_operations=False)
