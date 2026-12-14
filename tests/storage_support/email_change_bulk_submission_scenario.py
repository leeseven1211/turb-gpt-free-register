"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated


def bulk_creates_specs_collectively_with_one_snapshot_and_stable_ordinals_database_11(result):
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT t.account_id,i.ordinal,r.data FROM {operations._table("operation_tasks")} t '
            f'JOIN {operations._table("operation_batch_items")} i ON i.task_id=t.id '
            f'JOIN {operations._table("operation_runs")} r ON r.id=i.run_id '
            'WHERE i.batch_id=%s ORDER BY ordinal', (result['batch_id'],))
        rows = list(cur.fetchall())
    return rows
