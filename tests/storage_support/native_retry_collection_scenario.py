"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def task_row_database_1(task_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_tasks')} WHERE id=%s", (task_id,))
        return dict(cur.fetchone())


def late_previous_update_database_1(originals, run_locked, task_locked):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_runs')} WHERE id=%s FOR UPDATE",
                    (originals[0]["run_id"],))
        run_locked.set()
        if not task_locked.wait(10):
            raise RuntimeError("retry did not reach latest Run read")
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET updated_at=now() WHERE id=%s",
                    (originals[0]["task_id"],))
