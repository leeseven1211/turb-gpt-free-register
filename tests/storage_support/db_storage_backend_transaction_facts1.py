"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS
from tests.storage_support.isolation import require_isolated


def _row_versions_facts_1():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id, xmin::text AS v FROM {rs._qualified(ACCOUNTS)}")
        return {int(r["id"]): r["v"] for r in cur.fetchall()}


def legacy_promotion_json_is_backfilled_into_indexed_columns_facts_2(account_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT plus_promo_kind, plus_promo_eligible, plus_discount_eligible, plus_promo_discount_percentage, account_promotion_value, data FROM {rs._qualified(ACCOUNTS)} WHERE id=%s",
            (account_id,),
        )
        stored = cur.fetchone()
        cur.execute(
            "SELECT indexname FROM pg_indexes WHERE schemaname=%s AND tablename='registered_accounts'",
            (rs.postgres_store.schema_name(),),
        )
        indexes = {row["indexname"] for row in cur.fetchall()}
    return indexes, stored
