"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def active_query_does_not_initialize_sales_tables_observations_4():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (postgres.qualified("sales_items"),))
        observed_1 = cur.fetchone()[0]
    return observed_1
