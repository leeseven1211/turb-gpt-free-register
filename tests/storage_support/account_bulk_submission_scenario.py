"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def tasks_database_1():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT t.*,r.data AS run_data FROM {common._table('operation_tasks')} t JOIN {common._table('operation_runs')} r ON r.id=t.last_run_id ORDER BY t.id")
        return [dict(row) for row in cur.fetchall()]
