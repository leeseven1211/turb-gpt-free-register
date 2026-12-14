"""按注册作业、账号与作业链查找注册 Attempt。"""

from __future__ import annotations

from typing import Any
from core.storage.orm.array_predicates import array_member
from core.storage.task_query_context import readonly_task_query

from core.storage import registration
from core.storage.orm.registration_entities import RegistrationFact as Attempt
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm
from sqlalchemy import func, or_, select, union
from core.storage.orm.operation_commands import columns


def _attempt_from_cursor(cur, attempt_id: int) -> dict | None:
    return registration._row(orm.first(cur, Attempt, Attempt.id == int(attempt_id)))



def get_attempt(attempt_id: int) -> dict | None:
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        return registration._attempt_from_cursor(cur, int(attempt_id))



def get_attempts_by_ids(attempt_ids: list[int]) -> dict[int, dict]:
    if not attempt_ids:
        return {}
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        return {row["id"]: registration._row(row)
                for row in orm.rows(cur, Attempt, array_member(Attempt.id, attempt_ids))}



def get_attempt_by_job(job_id: int) -> dict | None:
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        job = MODELS['registration_jobs']
        statement = select(*columns(Attempt)).join(job, job.attempt_id == Attempt.id).where(job.id == int(job_id))
        found = orm.execute_rows(cur, statement)
        return registration._row(found[0] if found else None)



def get_attempts_for_root_jobs(root_job_ids: list[int], *, projection: str = "retry") -> dict[int, dict]:
    """按根任务批量读取 Attempt，供注册列表投影避免逐行查询。"""
    roots = sorted({int(value) for value in root_job_ids if value is not None})
    if not roots:
        return {}
    if not readonly_task_query():
        registration.init()
    table = registration._table("registration_attempts")
    with registration._connect() as conn, conn.cursor() as cur:
        if projection == "retry":
            # 保留两个索引分支的 UNION 和窄字段；私有密码只在数据库内判定存在性。
            fields = [getattr(Attempt, key) for key in (
                'id', 'root_job_id', 'source_root_job_id', 'account_id', 'email', 'email_snapshot', 'email_source',
                'checkpoint', 'remote_identity_state', 'remote_account_state', 'local_account_state', 'target_status')]
            fields.append(func.jsonb_build_object('has_password',
                func.nullif(func.btrim(func.coalesce(Attempt.private_context['password'].astext, '')), '').is_not(None)).label('data'))
            statement = union(select(*fields).where(array_member(Attempt.root_job_id, roots)),
                              select(*fields).where(array_member(Attempt.source_root_job_id, roots))).order_by(Attempt.id.desc())
            attempts = [{**item, 'data': registration._decode(item.get('data'))}
                        for item in orm.execute_rows(cur, statement)]
        else:
            attempts = [registration._row(item) for item in orm.rows(
                cur, Attempt, or_(array_member(Attempt.root_job_id, roots), array_member(Attempt.source_root_job_id, roots)),
                order=(Attempt.id.desc(),))]
    by_root: dict[int, dict] = {}
    for attempt in attempts:
        for raw_root_id in (attempt.get("root_job_id"), attempt.get("source_root_job_id")):
            if raw_root_id is None:
                continue
            try:
                root_id = int(raw_root_id)
            except (TypeError, ValueError):
                continue
            if root_id in roots:
                by_root.setdefault(root_id, attempt)
    return by_root



def get_latest_attempt_by_account(account_id: int) -> dict | None:
    """Return the newest durable registration attempt for one account."""
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        return registration._row(orm.first(cur, Attempt, Attempt.account_id == int(account_id),
                                          order=(Attempt.updated_at.desc(), Attempt.id.desc()), limit=1))



def get_latest_attempts_by_accounts(account_ids: list[int]) -> dict[int, dict]:
    if not account_ids:
        return {}
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        statement = select(*columns(Attempt)).distinct(Attempt.account_id).where(array_member(Attempt.account_id, account_ids)).order_by(
            Attempt.account_id, Attempt.updated_at.desc(), Attempt.id.desc())
        return {row['account_id']: registration._row(row) for row in orm.execute_rows(cur, statement)}



def list_attempts(*, limit: int = 100, checkpoint: str | None = None) -> list[dict]:
    registration.init()
    conditions = []
    if checkpoint is not None:
        conditions.append(Attempt.checkpoint == registration._validate_checkpoint(checkpoint))
    with registration._connect() as conn, conn.cursor() as cur:
        return [registration._row(item) for item in orm.rows(
            cur, Attempt, *conditions, order=(Attempt.id.desc(),), limit=max(1, int(limit)))]
