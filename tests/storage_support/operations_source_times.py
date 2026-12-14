"""历史任务时间的合成物理行与独立读取，不使用公开时间归一化。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def write_registration_clock(run_id, *, started_at, event_at):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET started_at=%s WHERE id=%s",
                    (started_at, run_id))
        cur.execute(f"UPDATE {postgres.qualified('operation_events')} SET created_at=%s "
                    "WHERE run_id=%s AND source_system='registration_progress'", (event_at, run_id))


def registration_clock_snapshot(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT started_at FROM {postgres.qualified('operation_runs')} WHERE id=%s", (run_id,))
        started_at = cur.fetchone()[0].isoformat()
        cur.execute(f"SELECT created_at FROM {postgres.qualified('operation_events')} WHERE run_id=%s", (run_id,))
        return started_at, [row[0].isoformat() for row in cur.fetchall()]


def write_legacy_account_clock(legacy_task_id, run_id, *, source_start, projected_start):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('account_action_tasks')} SET started_at=%s WHERE id=%s",
                    (source_start, legacy_task_id))
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET started_at=%s WHERE id=%s",
                    (projected_start, run_id))


def move_registration_created(job_id, created_at):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('registration_jobs')} SET created_at=%s WHERE id=%s",
                    (created_at, int(job_id)))


def set_task_times(rows):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        for task_id, created_at, updated_at in rows:
            cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET created_at=%s,updated_at=%s WHERE id=%s",
                        (created_at, updated_at, int(task_id)))
