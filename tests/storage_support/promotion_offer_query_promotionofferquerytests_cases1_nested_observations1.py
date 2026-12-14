"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def missing_plan_or_kind_never_proves_all_none_in_top_level_or_country_observations_3(account_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT account_snapshot_presence FROM {rs._qualified(rs.ACCOUNTS)} WHERE id = %s",
            (account_id,),
        )
        observed_1 = cur.fetchone()["account_snapshot_presence"]
    return observed_1
