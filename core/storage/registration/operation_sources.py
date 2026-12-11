"""操作任务读取注册来源与占用事实。"""
from __future__ import annotations

from core.storage import records

_ACTIVE_REGISTRATION_STATUSES = (
    "pending", "queued", "running", "stopping", "cancelling", "settling", "waiting", "debug_paused",
)


def retry_source_jobs(conn, job_ids: list[int]) -> dict[int, dict]:
    return {int(job["id"]): job for job in records.list_rows(
        records.JOBS, where="id=ANY(%s)", params=(job_ids,), conn=conn)}


def active_completion_registration(conn, account_ids: list[int], emails: list[str]):
    registration_ids, registration_emails = set(), set()
    with conn.cursor() as cur:
        cur.execute(f"""SELECT account_id,lower(btrim(email)) AS email FROM {records._qualified(records.JOBS)}
            WHERE COALESCE(NULLIF(job_type,''),'registration') IN ('registration','registration_resume')
              AND status=ANY(%s) AND (account_id=ANY(%s) OR lower(btrim(email))=ANY(%s))""",
            (list(_ACTIVE_REGISTRATION_STATUSES),
             account_ids, emails))
        for row in cur.fetchall():
            registration_ids.add(row["account_id"])
            registration_emails.add(row["email"])
    return registration_ids, registration_emails


def target_registrations(cur, account_ids: list[int], emails: list[str], *, job_table: str,
                         registration_types, registration_statuses) -> list[dict]:
    cur.execute(f"""SELECT account_id,email FROM {job_table}
        WHERE COALESCE(NULLIF(job_type,''),'registration')=ANY(%s) AND status=ANY(%s)
          AND (account_id=ANY(%s) OR LOWER(BTRIM(email))=ANY(%s))""",
                (list(registration_types), list(registration_statuses), account_ids, emails))
    return list(cur.fetchall())


def active_target_registrations(cur, account_ids: list[int], emails: list[str]) -> list[dict]:
    cur.execute(f"""SELECT account_id,email FROM {records._qualified(records.JOBS)}
        WHERE COALESCE(NULLIF(job_type,''),'registration') IN ('registration','registration_resume')
        AND status=ANY(%s) AND (account_id=ANY(%s) OR LOWER(BTRIM(email))=ANY(%s))""",
        (list(_ACTIVE_REGISTRATION_STATUSES), account_ids, emails))
    return list(cur.fetchall())
