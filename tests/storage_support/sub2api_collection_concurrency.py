"""Sub2API 两个集合刷新的事务、超时及死锁观测。"""

from core.storage import records, sub2api_monitor, sub2api
from core.storage.operations import store as operations
from psycopg import errors
from tests.storage_support.isolation import require_isolated


def set_original_job(original_id, task, status, *, cancelled_run):
    require_isolated()
    run_id = task["run"]["id"] if task else None
    if cancelled_run:
        with records.transaction() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {operations._table('operation_runs')} SET status='cancelled' WHERE id=%s",
                (run_id,),
            )
            cur.execute(
                f"UPDATE {operations._table('operation_tasks')} SET status='cancelled' WHERE id=%s",
                (task["id"],),
            )
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {sub2api._table()} SET status=%s,stage=%s,run_id=%s WHERE id=%s",
            (status, status, run_id, original_id),
        )


def flush_concurrently(item, backend, both_locked):
    require_isolated()
    try:
        with records.transaction() as conn, conn.cursor() as cur:
            cur.execute("SET LOCAL lock_timeout='5s'")
            sub2api_monitor.queue_sync_many(conn, backend, [item])
            both_locked.wait(timeout=5)
            return sub2api_monitor.enqueue_due_many(
                "frozen-backend", include_retries=True, conn=conn
            )
    except errors.DeadlockDetected:
        return {"error": "deadlock"}
