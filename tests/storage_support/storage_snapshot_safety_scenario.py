"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def nested_data_filters_reserved_and_promoted_keys_database_11(account_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT data FROM {rs._qualified(rs.ACCOUNTS)} WHERE id = %s",
            (account_id,),
        )
        data = cur.fetchone()["data"]
    return data


def nested_data_survives_partial_patch_with_shallow_jsonb_merge_database_8(job_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT data FROM {rs._qualified(rs.JOBS)} WHERE id = %s",
            (job_id,),
        )
        observed_1 = cur.fetchone()['data']
    return observed_1
