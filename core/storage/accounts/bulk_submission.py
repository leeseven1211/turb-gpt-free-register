"""账号批量受理的持锁读取和同事务状态写入。"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from sqlalchemy import Text, bindparam, func, or_, select, true, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.array_predicates import array_member
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.operation_entities import OperationBatch, OperationRun, OperationTask
from core.storage.orm.session import orm_session
from core.storage.orm.operation_commands import operation_session

from psycopg.rows import dict_row

from core.storage import records
from core.storage.accounts import stage_claims
from core.storage.operations import bulk_retry_projection, common, schema


@contextmanager
def _submission_transaction():
    """由调用方确定受理范围，成功退出后才提交。"""
    records.init()
    schema.init_operation_schema()
    with common._connect() as conn:
        yield conn


def _lock_accounts(conn, account_ids):
    """按 ID 顺序锁定本批账号。"""
    model = record_model(records.ACCOUNTS)
    statement = select(model).where(array_member(model.id, account_ids)).order_by(model.id).with_for_update()
    with orm_session(conn) as session:
        return {int(row.id): records.merge_row(records.ACCOUNTS, entity_row(records.ACCOUNTS, row)) for row in session.scalars(statement)}


def _first_runs_for_sources(conn, source_system, source_ids):
    """查询原请求来源对应的首个 Run，供幂等回执复用。"""
    task, run = OperationTask, OperationRun
    first = select(run.id, run.status).where(run.task_id == task.id).order_by(run.run_no, run.id).limit(1).lateral('r')
    statement = select(task.id.label('task_id'), task.account_id, task.source_id, task.source_system, task.trigger,
        task.email_snapshot.label('email'), task.data, task.status.label('task_status'), first.c.id.label('run_id'), first.c.status).join(
            first, true()).where(task.source_system == source_system, array_member(task.source_id, source_ids))
    with operation_session(conn) as session:
        return {int(row['account_id']): dict(row) for row in session.execute(statement).mappings()}


def _active_runs_for_accounts(conn, account_ids, family):
    model = OperationRun
    statement = select(model.account_id, model.resource_family, model.task_id, model.id.label('run_id'), model.status).where(
        array_member(model.account_id, account_ids), model.resource_family == family,
        model.status.in_(list(common._ACTIVE_RUN_STATUSES))).order_by(model.account_id, model.id)
    with operation_session(conn) as session:
        return {int(row['account_id']): dict(row) for row in session.execute(statement).mappings()}


def _registration_conflicts(conn, account_ids, emails):
    """保留按账号 ID 及规范邮箱查找活动注册和注册续跑的方式。"""
    registration_ids, registration_emails = set(), set()
    model = record_model(records.JOBS)
    normalized = func.lower(func.btrim(model.email))
    statement = select(model.account_id, normalized.label('email')).where(
        model.status.in_(['pending', 'queued', 'running', 'stopping', 'cancelling', 'settling', 'waiting', 'debug_paused']),
        func.coalesce(func.nullif(model.job_type, ''), 'registration').in_(('registration', 'registration_resume')),
        or_(array_member(model.account_id, account_ids), array_member(normalized, emails, Text())))
    with orm_session(conn) as session:
        for row in session.execute(statement).mappings():
            if row.get("account_id"):
                registration_ids.add(int(row["account_id"]))
            registration_emails.add(str(row.get("email") or ""))
    return registration_ids, registration_emails


def _claim_stages(conn, account_ids, *, stage, trigger):
    """沿用单账号阶段占用判据，以一条更新领取当前可用的账号。"""
    guard, guard_args = stage_claims.stage_claim_guard(stage, require_alive=stage == "live_check")
    at = datetime.now().isoformat(timespec="seconds")
    changes = {
        f"{stage}_status": "queued", f"{stage}_trigger": trigger, f"{stage}_queued_at": at,
        f"{stage}_started_at": None, f"{stage}_error": None, "updated_at": at,
    }
    if stage == "plan_check":
        changes.update(plan_check_deadline_at=None, plan_check_completed_at=None)
    else:
        changes.update(live_check_ok=False, live_checked_at=None, live_check_http_status=None)
    claimed = records.patch_rows_where_returning(
        records.ACCOUNTS, changes=changes, where=f"id=ANY(%s) AND ({guard})",
        params=(account_ids, *guard_args), conn=conn, id_only=True,
    )
    return {int(row["id"]) for row in claimed}


def _finish_batch(conn, batch_id, skipped):
    """更新本批跳过明细和状态投影。"""
    model = OperationBatch
    statement = update(model).where(model.id == batch_id).values(skipped_count=len(skipped),
        data=model.data.op('||')(bindparam('skipped', {'skipped': skipped, 'skipped_count': len(skipped)}, type_=JSONB)),
    ).execution_options(synchronize_session=False)
    with operation_session(conn) as session:
        session.execute(statement)
    with conn.cursor(row_factory=dict_row) as cur:
        bulk_retry_projection.refresh_batches_many(cur, [batch_id])


class SubmissionBatch:
    """持有单次账号受理事务，业务层只能调用有限领域操作。"""

    __slots__ = ("__conn",)

    def __init__(self, conn):
        self.__conn = conn

    def _connection(self):
        if self.__conn is None:
            raise RuntimeError("账号受理工作单元已结束")
        return self.__conn

    def _close(self):
        self.__conn = None

    def lock_accounts(self, account_ids):
        return _lock_accounts(self._connection(), account_ids)

    def first_runs_for_sources(self, source_system, source_ids):
        return _first_runs_for_sources(self._connection(), source_system, source_ids)

    def active_runs_for_accounts(self, account_ids, family):
        return _active_runs_for_accounts(self._connection(), account_ids, family)

    def registration_conflicts(self, account_ids, emails):
        return _registration_conflicts(self._connection(), account_ids, emails)

    def claim_stages(self, account_ids, *, stage, trigger):
        return _claim_stages(self._connection(), account_ids, stage=stage, trigger=trigger)

    def create_batch(self, *, task_type, requested_count, trigger, title):
        from core.storage.operations import bulk_submission

        return bulk_submission.create_batch(conn=self._connection(), task_type=task_type,
            requested_count=requested_count, trigger=trigger, title=title)

    def create_specs(self, specifications):
        from core.storage.operations import bulk_submission

        return bulk_submission.create_specs(specifications, conn=self._connection())

    def finish_batch(self, batch_id, skipped):
        return _finish_batch(self._connection(), batch_id, skipped)


@contextmanager
def submission_scope():
    """沿用原连接和提交边界，不将连接交给业务层。"""
    with _submission_transaction() as conn:
        batch = SubmissionBatch(conn)
        try:
            yield batch
        finally:
            batch._close()
