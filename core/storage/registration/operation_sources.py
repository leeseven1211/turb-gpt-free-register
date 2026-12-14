"""操作任务读取注册来源与占用事实。"""

from __future__ import annotations

from core.storage.orm.array_predicates import array_member
from core.storage import records
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm
from sqlalchemy import Text, func, or_

_ACTIVE_REGISTRATION_STATUSES = (
    "pending", "queued", "running", "stopping", "cancelling", "settling", "waiting", "debug_paused",
)


def retry_source_jobs(conn, job_ids: list[int]) -> dict[int, dict]:
    return {int(job["id"]): job for job in records.list_rows(
        records.JOBS, where="id=ANY(%s)", params=(job_ids,), conn=conn)}


def active_completion_registration(conn, account_ids: list[int], emails: list[str]):
    registration_ids, registration_emails = set(), set()
    Job = MODELS['registration_jobs']
    with conn.cursor() as cur:
        rows = orm.rows(cur, Job,
            func.coalesce(func.nullif(Job.job_type, ''), 'registration').in_(['registration', 'registration_resume']),
            Job.status.in_(_ACTIVE_REGISTRATION_STATUSES),
            or_(array_member(Job.account_id, account_ids), array_member(func.lower(func.btrim(Job.email)), emails, Text())),
            fields=[Job.account_id, func.lower(func.btrim(Job.email)).label('email')])
        for row in rows:
            registration_ids.add(row['account_id'])
            registration_emails.add(row['email'])
    return registration_ids, registration_emails


def target_registrations(
    cur,
    account_ids: list[int],
    emails: list[str],
    *,
    job_table: str,
    registration_types,
    registration_statuses,
) -> list[dict]:
    from core.storage.orm.registration_source_alias import registration_source_model

    Job = (
        MODELS["registration_jobs"]
        if job_table == records._qualified(records.JOBS)
        else registration_source_model(job_table)
    )
    return orm.rows(
        cur,
        Job,
        func.coalesce(func.nullif(Job.job_type, ""), "registration").in_(registration_types),
        Job.status.in_(registration_statuses),
        or_(
            array_member(Job.account_id, account_ids),
            array_member(func.lower(func.btrim(Job.email)), emails, Text()),
        ),
        fields=[Job.account_id, Job.email],
    )


def active_target_registrations(cur, account_ids: list[int], emails: list[str]) -> list[dict]:
    Job = MODELS['registration_jobs']
    return orm.rows(cur, Job,
        func.coalesce(func.nullif(Job.job_type, ''), 'registration').in_(['registration', 'registration_resume']),
        Job.status.in_(_ACTIVE_REGISTRATION_STATUSES),
        or_(array_member(Job.account_id, account_ids), array_member(func.lower(func.btrim(Job.email)), emails, Text())), fields=[Job.account_id, Job.email])
