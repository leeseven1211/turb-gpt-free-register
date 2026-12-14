"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def live_bulk_creates_native_tasks_without_single_enqueue_or_external_calls_observations_6():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT task_type,account_id FROM {common._table('operation_tasks')} ORDER BY account_id")
        observed_1 = [(row["task_type"], row["account_id"]) for row in cur.fetchall()]
    return observed_1
