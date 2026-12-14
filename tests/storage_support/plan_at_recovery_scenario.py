"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import store as operation
from tests.storage_support.isolation import require_isolated


def old_worker_cannot_start_refresh_or_write_new_at_database_3(context):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_runs')} SET execution_id=%s WHERE id=%s",
                    ("replacement-worker", context.run_id))
