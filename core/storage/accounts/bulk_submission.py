"""账号批量受理的持锁读取和同事务状态写入。"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import json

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
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT * FROM {records._qualified(records.ACCOUNTS)} "
            "WHERE id=ANY(%s) ORDER BY id FOR UPDATE",
            (account_ids,),
        )
        return {int(row["id"]): records.merge_row(records.ACCOUNTS, row) for row in cur.fetchall()}


def _first_runs_for_sources(conn, source_system, source_ids):
    """查询原请求来源对应的首个 Run，供幂等回执复用。"""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"""SELECT t.id AS task_id,t.account_id,t.source_id,t.source_system,t.trigger,
                    t.email_snapshot AS email,t.data,t.status AS task_status,
                    r.id AS run_id,r.status FROM {common._table('operation_tasks')} t
                JOIN LATERAL (SELECT id,status FROM {common._table('operation_runs')}
                    WHERE task_id=t.id ORDER BY run_no,id LIMIT 1) r ON TRUE
                WHERE t.source_system=%s AND t.source_id=ANY(%s)""",
            (source_system, source_ids),
        )
        return {int(row["account_id"]): dict(row) for row in cur.fetchall()}


def _active_runs_for_accounts(conn, account_ids, family):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"""SELECT account_id,resource_family,task_id,id AS run_id,status
                FROM {common._table('operation_runs')}
                WHERE account_id=ANY(%s) AND resource_family=%s AND status=ANY(%s)
                ORDER BY account_id,id""",
            (account_ids, family, list(common._ACTIVE_RUN_STATUSES)),
        )
        return {int(row["account_id"]): dict(row) for row in cur.fetchall()}


def _registration_conflicts(conn, account_ids, emails):
    """保留按账号 ID 及规范邮箱查找活动注册和注册续跑的方式。"""
    registration_ids, registration_emails = set(), set()
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"""SELECT account_id,LOWER(BTRIM(email)) AS email FROM {records._qualified(records.JOBS)}
                WHERE status=ANY(%s) AND COALESCE(NULLIF(job_type,''),'registration') IN ('registration','registration_resume')
                  AND (account_id=ANY(%s) OR LOWER(BTRIM(email))=ANY(%s))""",
            (["pending", "queued", "running", "stopping", "cancelling", "settling", "waiting", "debug_paused"],
             account_ids, emails),
        )
        for row in cur.fetchall():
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
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"UPDATE {common._table('operation_batches')} "
            "SET skipped_count=%s,data=data || %s::jsonb WHERE id=%s",
            (len(skipped), json.dumps({"skipped": skipped, "skipped_count": len(skipped)}, ensure_ascii=False),
             batch_id),
        )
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
