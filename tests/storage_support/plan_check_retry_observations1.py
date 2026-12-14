"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage.operations import store as operation
from tests.storage_support.isolation import require_isolated


def _assert_original_task_unchanged_observations_1(task):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT status, last_run_id FROM {operation._table('operation_tasks')} WHERE id=%s",
            (int(task["id"]),),
        )
        persisted_task = cur.fetchone()
        cur.execute(
            f"SELECT COUNT(*) AS total FROM {operation._table('operation_runs')} WHERE task_id=%s",
            (int(task["id"]),),
        )
        observed_1 = int(cur.fetchone()["total"])
    return observed_1, persisted_task
