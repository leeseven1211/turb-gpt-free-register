"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage.operations import store as operation
from tests.storage_support.isolation import require_isolated


def multi_country_401_refreshes_once_and_keeps_successful_country_observations_14():
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {operation._table('operation_tasks')}")
        observed_1 = cur.fetchone()["n"]
    return observed_1
