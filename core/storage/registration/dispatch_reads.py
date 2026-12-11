"""注册派发和自动重试使用的候选集合读取。"""
from __future__ import annotations

from psycopg.rows import dict_row

from core.storage import postgres, records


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
        cur.execute(
            f"""SELECT j.id, j.email, j.status, j.job_type, j.data,
                       COALESCE(j.job_retry_attempt, 0) AS retry_attempt
                FROM {table} j
                WHERE j.status = 'failed'
                  AND j.job_type IN ('registration', 'registration_resume')
                  AND NOT EXISTS (
                      SELECT 1 FROM {table} child WHERE child.parent_job_id = j.id
                  )
                  AND COALESCE(j.job_retry_attempt, 0) < %s
                ORDER BY j.id DESC
                LIMIT %s""",
            (int(max_attempts), scan_limit),
        )
        return cur.fetchall()
