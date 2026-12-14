"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated



def setup_terminal_retries_append_to_the_original_task_fixture(first_result):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed' WHERE id=%s",
                    (first_result["run_id"],))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s",
                    (first_result["operation_task_id"],))
