"""销售任务的事务锁、原请求回执与作业读取。"""
from __future__ import annotations

from core.storage import postgres, records
from core.storage.operations import store as operations


def lock_sales_request(conn, key):
    records.advisory_xact_lock(conn, f"sales:{postgres.schema_name()}:{key}")


def read_sales_request(source_system, source_id, *, conn):
    tasks = operations._table("operation_tasks")
    runs = operations._table("operation_runs")
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT t.id AS task_id, t.data, r.id AS run_id, r.status
            FROM {tasks} t LEFT JOIN LATERAL (
                SELECT id, status FROM {runs} WHERE task_id=t.id ORDER BY run_no DESC LIMIT 1
            ) r ON TRUE
            WHERE t.source_system=%s AND t.source_id=%s
            """, (source_system, source_id))
        return cur.fetchone()


def active_sales_payloads(task_type, source_system, *, conn):
    tasks = operations._table("operation_tasks")
    runs = operations._table("operation_runs")
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT t.data
            FROM {tasks} t JOIN {runs} r ON r.task_id=t.id
            WHERE t.task_type=%s AND t.source_system=%s
              AND r.status IN ('queued','running','cancelling','settling','stopping','waiting')
            """, (task_type, source_system))
        return [row["data"] for row in cur.fetchall()]


def list_sales_job_rows(task_type, source_system, *, limit):
    operations.init()
    tasks = operations._table("operation_tasks")
    runs = operations._table("operation_runs")
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"""
            SELECT t.id, t.data, r.id AS run_id, r.status, r.result_summary,
                   r.error_code, r.error_message, t.created_at, t.updated_at
            FROM {tasks} t JOIN LATERAL (
                SELECT id, status, result_summary, error_code, error_message, created_at
                FROM {runs} WHERE task_id=t.id ORDER BY run_no DESC LIMIT 1
            ) r ON TRUE
            WHERE t.task_type=%s AND t.source_system=%s AND t.task_deleted_by_user IS FALSE
            ORDER BY r.created_at DESC, r.id DESC LIMIT %s
            """, (task_type, source_system, limit))
        return cur.fetchall()
