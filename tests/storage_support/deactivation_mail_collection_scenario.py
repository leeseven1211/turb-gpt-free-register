"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def enqueue_uses_collection_specs_and_global_hme_anchor_database_8():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT account_id,data FROM {common._table('operation_runs')} ORDER BY id")
        runs = cur.fetchall()
    return runs
