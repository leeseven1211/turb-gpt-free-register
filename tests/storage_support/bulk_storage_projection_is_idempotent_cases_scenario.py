"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated


def cancel_queued_and_preserve_owned_history_database_3():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {common.table('operation_runs')}")
