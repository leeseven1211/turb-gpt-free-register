"""操作历史保留测试的到期事实和独立 SQL 读数。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def age_terminal_tasks(task_ids, *, include_runs=False, stale_failed=False):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        status = "status='failed'," if stale_failed else ""
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET {status}completed_at=now()-interval '8 days' "
                    "WHERE id=ANY(%s)", (list(map(int, task_ids)),))
        if include_runs:
            cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET {status}completed_at=now()-interval '8 days' "
                        "WHERE task_id=ANY(%s)", (list(map(int, task_ids)),))


def mark_task_request_unknown(task_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='request_unknown' WHERE id=%s", (int(task_id),))


def add_pending_dependency(task):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('operation_task_dependencies')}
            (parent_source_system,parent_source_id,child_source_system,child_source_id,dependency_type)
            VALUES (%s,%s,'native_operations','pending-child','account_completion')""",
            (str(task["source_system"]), str(task["source_id"])))


def age_batch(batch_id, *, empty_status=None):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        if empty_status is None:
            cur.execute(f"UPDATE {postgres.qualified('operation_batches')} SET completed_at=now()-interval '8 days' "
                        "WHERE id=%s", (int(batch_id),))
        else:
            cur.execute(f"UPDATE {postgres.qualified('operation_batches')} SET status=%s,created_at=now()-interval '8 days'"
                        + (",completed_at=now()-interval '8 days'" if empty_status == "failed" else "")
                        + " WHERE id=%s", (empty_status, int(batch_id)))


def batch_count(batch_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {postgres.qualified('operation_batches')} WHERE id=%s", (int(batch_id),))
        return cur.fetchone()[0]


def batch_ids():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {postgres.qualified('operation_batches')} ORDER BY id")
        return [row[0] for row in cur.fetchall()]


def batch_status(batch_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status FROM {postgres.qualified('operation_batches')} WHERE id=%s", (int(batch_id),))
        return cur.fetchone()[0]


def retention_index_definition():
    schema = require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT indexdef FROM pg_indexes WHERE schemaname=%s AND indexname='idx_operation_tasks_retention'",
                    (schema,))
        row = cur.fetchone()
        return row[0] if row is not None else None


def orphan_runtime_run(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET heartbeat_at=now()-interval '1 hour' WHERE id=%s",
                    (run_id,))
        cur.execute(f"UPDATE {postgres.qualified('account_operation_leases')} SET expires_at=now()-interval '1 minute' "
                    "WHERE run_id=%s", (run_id,))
