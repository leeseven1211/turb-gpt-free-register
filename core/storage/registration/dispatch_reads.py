"""注册派发和自动重试使用的候选集合读取。"""
from __future__ import annotations

from psycopg.rows import dict_row

from core.storage import postgres, records
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm
from sqlalchemy import exists, func, select
from sqlalchemy.orm import aliased


def pending_jobs() -> list[dict]:
    return records.list_rows(
        records.JOBS,
        where='"status" = %s AND COALESCE(data->>\'registration_dispatch_ready\', '
              'data->\'data\'->>\'registration_dispatch_ready\', \'true\') <> \'false\'',
        params=("pending",), order_by="id",
    )


def auto_retry_candidates(max_attempts: int, *, scan_limit: int) -> list[dict]:
    table = postgres.qualified("registration_jobs")
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        Job = MODELS['registration_jobs']
        child = aliased(Job)
        return orm.rows(cur, Job, Job.status == 'failed', Job.job_type.in_(['registration', 'registration_resume']),
            ~exists(select(child.id).where(child.parent_job_id == Job.id)),
            func.coalesce(Job.job_retry_attempt, 0) < int(max_attempts),
            fields=[Job.id, Job.email, Job.status, Job.job_type, Job.data,
                    func.coalesce(Job.job_retry_attempt, 0).label('retry_attempt')],
            order=(Job.id.desc(),), limit=scan_limit)
