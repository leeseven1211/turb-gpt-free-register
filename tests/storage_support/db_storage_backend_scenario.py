"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS, JOBS
from tests.storage_support.isolation import require_isolated


def half_price_promotion_is_persisted_without_legacy_trial_eligibility_database_9(account_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT plus_promo_kind, plus_promo_discount_percentage, "
            f"account_promotion_value, data FROM {rs._qualified(ACCOUNTS)} WHERE id=%s",
            (account_id,),
        )
        stored = cur.fetchone()
    return stored


def legacy_promotion_json_is_backfilled_into_indexed_columns_database_16(account_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT plus_promo_discount_percentage, account_promotion_value, data "
            f"FROM {rs._qualified(ACCOUNTS)} WHERE id=%s",
            (account_id,),
        )
        reconciled = cur.fetchone()
    return reconciled


def recovery_only_rewrites_interrupted_rows_database_4():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id, xmin::text AS v FROM {rs._qualified(JOBS)}")
        after = {int(r["id"]): r["v"] for r in cur.fetchall()}
    return after
