"""执行准入所需的队列和批次额度读取。"""
from __future__ import annotations

from psycopg.rows import dict_row

from core.storage import postgres, records
from core.storage.operations import store


def operation_batch_worker_limit(conn, batch_id: int) -> int | None:
    with conn.cursor() as cur:
        cur.execute(f"SELECT data->>'workers' FROM {store._table('operation_batches')} WHERE id=%s", (batch_id,))
        row = cur.fetchone()
        return int(row[0]) if row and row[0] else None


def read_managed_batch_limit(conn, run_id: int) -> dict | None:
    with conn.cursor() as cur:
        cur.execute(f"""SELECT c.batch_id,c.desired_workers FROM {store._table('operation_batch_controls')} c
            JOIN {store._table('operation_batch_target_rounds')} tr ON tr.batch_id=c.batch_id
            JOIN {store._table('operation_batch_run_links')} l ON l.target_round_id=tr.id
            WHERE l.run_id=%s AND l.relation IN ('owned_root','owned_child','owned_continuation')""", (run_id,))
        return cur.fetchone()


def read_managed_batch_limits(conn, managed_ids: list[int]) -> dict[int, dict]:
    with conn.cursor() as cur:
        cur.execute(f"""SELECT l.run_id,c.batch_id,c.desired_workers
            FROM {store._table('operation_batch_run_links')} l
            JOIN {store._table('operation_batch_target_rounds')} tr ON tr.id=l.target_round_id
            JOIN {store._table('operation_batch_controls')} c ON c.batch_id=tr.batch_id
            WHERE l.run_id=ANY(%s) AND l.relation IN ('owned_root','owned_child','owned_continuation')""", (managed_ids,))
        return {int(row["run_id"]): row for row in cur.fetchall()}


def read_queued_counts() -> tuple[list[dict], int]:
    store.init()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT t.task_type,
                jsonb_build_object('registration_driver',r.data->>'registration_driver') AS data,
                COUNT(*) AS queued,MIN(r.created_at) AS oldest
            FROM {store._table('operation_runs')} r
            JOIN {store._table('operation_tasks')} t ON t.last_run_id=r.id
            WHERE r.status='queued' AND r.cancel_requested_at IS NULL
              AND (r.next_attempt_at IS NULL OR r.next_attempt_at<=now())
              AND r.source_system<>'registration_jobs'
            GROUP BY t.task_type,r.data->>'registration_driver'""")
        rows = list(cur.fetchall())
        cur.execute(f"""SELECT COUNT(*) FROM {store._table('operation_runs')} r
            JOIN {store._table('operation_tasks')} t ON t.last_run_id=r.id
            WHERE r.status='queued' AND r.cancel_requested_at IS NULL AND r.next_attempt_at>now()""")
        scheduled = int(cur.fetchone()["count"])
        cur.execute(f"""SELECT job_type AS task_type,
                jsonb_build_object('registration_driver',data #>> '{{config_snapshot,registration_driver}}') AS data,
                'registration:' || COALESCE(NULLIF(batch_id, ''), id::text) AS batch_key,
                data->>'batch_workers' AS batch_limit,
                COUNT(*) AS queued,MIN(created_at) AS oldest
            FROM {postgres.qualified(records.JOBS.name)} WHERE status='pending'
            GROUP BY job_type,data #>> '{{config_snapshot,registration_driver}}',batch_key,batch_limit""")
        for row in cur.fetchall():
            row = dict(row)
            if row["task_type"] == "twofa_retry":
                row["task_type"] = "account_setup_retry"
            rows.append(row)
        cur.execute(f"SELECT COUNT(*) AS queued,MIN(created_at) AS oldest FROM {store._table('operation_task_dependencies')} WHERE status='ready'")
        dependency = cur.fetchone()
        if dependency["queued"]:
            rows.append({"task_type": "account_setup_retry", "data": {}, **dependency})
    return rows, scheduled
