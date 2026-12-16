"""隔离事务中直接检验注册进度的增量入口和两行锁竞争。"""
from contextlib import contextmanager

from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def project_changes(job, pending):
    require_isolated()
    from core.storage.operations.projection_progress import try_project_progress

    with common._connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout='500ms'")
        applied = try_project_progress(cur, job, pending)
        if not applied:
            conn.rollback()
        return applied


def project_backlog(job_id, task_id, run_id, pending):
    require_isolated()
    from core.storage.operations.projection_progress import project_pending_events

    with common._connect() as conn, conn.cursor() as cur:
        project_pending_events(cur, job_id, task_id, run_id, "registration", pending)


@contextmanager
def contested_projection(task, *, hold_task):
    require_isolated()
    table, identity = ("operation_tasks", task["id"]) if hold_task else ("operation_runs", task["last_run_id"])
    with common._connect() as conn:
        conn.execute(f"SELECT id FROM {common._table(table)} WHERE id=%s FOR UPDATE", (identity,))
        yield


def mark_completion_handoff(run_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_runs')} "
                     "SET data=data || jsonb_build_object('completion_handoff',true) WHERE id=%s", (run_id,))
