"""换邮批次的幂等读写和活动账号查询，复用调用方事务。"""
from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import bindparam, func, select, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_entities import OperationBatch, OperationRun
from core.storage.orm.operation_commands import operation_session

from psycopg.rows import dict_row

from core.storage import records
from core.storage.accounts.bulk_submission import SubmissionBatch, _submission_transaction
from core.storage.operations import common


def lock_and_read_request(conn, identity: str) -> dict | None:
    source_id = f"email-change-bulk:{identity}"
    records.advisory_xact_lock(conn, source_id)
    statement = select(OperationBatch.data).where(OperationBatch.source_system == 'native_operations',
        OperationBatch.source_id == source_id)
    with operation_session(conn) as session:
        row = session.execute(statement).mappings().first()
        return dict(row) if row is not None else None


def active_account_ids(conn, account_ids, family: str) -> set[int]:
    model = OperationRun
    statement = select(model.account_id, model.task_id, model.id.label('run_id')).where(array_member(model.account_id, account_ids),
        model.resource_family == family, model.status.in_(list(common._ACTIVE_RUN_STATUSES)))
    with operation_session(conn) as session:
        return {int(row['account_id']) for row in session.execute(statement).mappings()}


def save_result(conn, *, identity: str | None, fingerprint: str, result: dict) -> None:
    model = OperationBatch
    metadata = {'skipped': result['skipped'], 'email_change_request': identity,
        'request_fingerprint': fingerprint, 'submission_result': result}
    statement = update(model).where(model.id == result['batch_id']).values(skipped_count=result['skipped_count'],
        status='queued' if result['started'] else 'failed',
        source_id=func.coalesce(f'email-change-bulk:{identity}' if identity else None, model.source_id),
        data=model.data.op('||')(bindparam('submission_metadata', metadata, type_=JSONB)),
    ).execution_options(synchronize_session=False)
    with operation_session(conn) as session:
        session.execute(statement)


class EmailChangeBatch(SubmissionBatch):
    """邮箱换绑受理的请求幂等、活动占用和回执写入。"""

    __slots__ = ()

    def lock_and_read_request(self, identity):
        return lock_and_read_request(self._connection(), identity)

    def active_account_ids(self, account_ids, family):
        return active_account_ids(self._connection(), account_ids, family)

    def save_result(self, *, identity, fingerprint, result):
        return save_result(self._connection(), identity=identity, fingerprint=fingerprint, result=result)


@contextmanager
def submission_scope():
    with _submission_transaction() as conn:
        batch = EmailChangeBatch(conn)
        try:
            yield batch
        finally:
            batch._close()


def is_local_source(source: str) -> bool:
    """只暴露来源支持性，避免换绑服务持有本地库存行表定义。"""
    from core.storage.email.local_inventory import TABLES

    return source in TABLES
