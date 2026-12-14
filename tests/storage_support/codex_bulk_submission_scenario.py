"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated


def upload_backend_config_failure_keeps_both_bulk_routes_classified_database_4():
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS n FROM {operations._table('operation_tasks')}")
        observed_1 = cur.fetchone()['n']
        cur.execute(f"SELECT COUNT(*) AS n FROM {operations._table('operation_batches')}")
        observed_2 = cur.fetchone()['n']
    return observed_1, observed_2


def failed_set_creation_rolls_back_batch_tasks_and_account_projection_database_3():
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS n FROM {operations._table('operation_batches')}")
        observed_1 = cur.fetchone()['n']
    return observed_1


def reused_refresh_keeps_original_batch_and_frozen_snapshot_database_9():
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS n FROM {operations._table('operation_batches')}")
        observed_1 = cur.fetchone()['n']
    return observed_1
