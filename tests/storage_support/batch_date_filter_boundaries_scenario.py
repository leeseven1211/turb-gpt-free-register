"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def batch_at_database_5(batch, timestamp):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_batch_controls')} SET created_at=%s WHERE batch_id=%s",
                    (timestamp, batch["id"]))
