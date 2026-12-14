"""原生重试测试的固定事实范围与独立历史快照。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def failed_retry_tasks(count=1, *, task_type="fixture_native", source_system="native_operations", account_offset=0):
    require_isolated()
    specs = [{"task_type": task_type, "account_id": index + account_offset,
        "email": f"center-retry-{index + account_offset}@example.test", "source_system": source_system,
        "source_id": f"fixture-{task_type}-{index + account_offset}",
        "data": {"task_only": "preserved", "shared": "task"}} for index in range(1, count + 1)]
    with store._connect() as conn:
        submitted = [store.create_runtime_task(**spec, conn=conn) for spec in specs]
        created = [{"task_id": row["id"], "run_id": row["run"]["id"]} for row in submitted]
        with conn.cursor() as cur:
            cur.execute(f"""UPDATE {store._table('operation_runs')} SET status='failed',completed_at=now(),
                data=data || '{{"previous_only":"preserved","shared":"previous", "remote_intent":{{"kind":"remote_write"}},
                "remote_receipt":{{"outcome":"unknown"}}}}'::jsonb WHERE id=ANY(%s)""", ([row["run_id"] for row in created],))
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed',completed_at=now(),"
                        "error_code='prior-failure',target_status='failed' WHERE id=ANY(%s)", ([row["task_id"] for row in created],))
    return created


def run_history(*, attempt=None, task_id=None, appended_only=False):
    require_isolated()
    filters, parameters = [], []
    if attempt is not None:
        filters.append('run_no=%s')
        parameters.append(attempt)
    if task_id is not None:
        filters.append('task_id=%s')
        parameters.append(task_id)
    if appended_only:
        filters.append('run_no>1')
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_runs')} WHERE " + (' AND '.join(filters) or 'TRUE') + ' ORDER BY id', parameters)
        return [dict(row) for row in cur.fetchall()]


def task_history(*, task_id=None):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_tasks')} WHERE "
                    + ('id=%s' if task_id is not None else 'TRUE') + ' ORDER BY id', (task_id,) if task_id is not None else ())
        return [dict(row) for row in cur.fetchall()]


def batch_history(batch_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_batches')} WHERE id=%s ORDER BY id", (batch_id,))
        return [dict(row) for row in cur.fetchall()]


def event_history(*, queued_only=False):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_events')} WHERE "
                    + ("event_type='run.queued'" if queued_only else 'TRUE') + ' ORDER BY id')
        return [dict(row) for row in cur.fetchall()]
