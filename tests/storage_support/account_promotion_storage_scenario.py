"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def success_saves_both_plans_in_data_and_plan_snapshot_database_6(fixture_account_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT data FROM {rs._qualified(rs.ACCOUNTS)} WHERE id=%s",
            (fixture_account_id,),
        )
        stored = cur.fetchone()["data"]
    return stored
