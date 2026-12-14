"""操作状态投影的冲突历史行与原始状态断言。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def write_stale_task_terminal(task_id, *, status, completed_at):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status=%s,current_stage='complete',completed_at=%s "
                    "WHERE id=%s", (status, completed_at, int(task_id)))


def write_stale_compatibility_projection(task_id, run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='running',progress_stage='queued',"
                    "completed_at=NULL,error_message='stale projection' WHERE id=%s", (run_id,))
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='running',current_stage='queued',"
                    "completed_at=NULL WHERE id=%s", (int(task_id),))


def run_status(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status FROM {postgres.qualified('operation_runs')} WHERE id=%s", (run_id,))
        return cur.fetchone()[0]


def expire_run_heartbeat(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET heartbeat_at=now()-interval '1 hour' WHERE id=%s",
                    (run_id,))


def expire_dependency_claim(dependency_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_task_dependencies')} "
                    "SET updated_at=now()-interval '1 hour' WHERE id=%s", (int(dependency_id),))


def set_legacy_event_time(created_at):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_events')} SET created_at=%s WHERE event_uuid=%s",
                    (created_at, "legacy-event"))


def bind_native_run_log(task_id, run_id, log_file):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET source_system='native_operations' WHERE id=%s", (task_id,))
        conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET log_file=%s WHERE id=%s", (str(log_file), run_id))


def set_failed_task_and_run(task_id, run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='failed' WHERE id=%s", (run_id,))
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='failed' WHERE id=%s", (task_id,))


def replace_active_sentinel_cache(tasks):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='running',data=data || %s::jsonb WHERE id=ANY(%s)",
                    ('{"cache_key":"' + 'f' * 64 + '"}', [task['run']['id'] for task in tasks]))
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='running' WHERE id=ANY(%s)",
                    ([task['id'] for task in tasks],))
