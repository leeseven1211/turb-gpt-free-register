"""固定 SQL 场景，只回传已加载的观测值。"""

import json
from core.storage import records as rs
from core.storage.records import ACCOUNTS, JOBS
from tests.storage_support.isolation import require_isolated


def legacy_promotion_json_is_backfilled_into_indexed_columns_facts_1(account_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {rs._qualified(ACCOUNTS)} SET data = data || %s::jsonb WHERE id=%s",
            (json.dumps({"plus_promo_kind": "discount", "plus_promo_discount_percentage": 20}), account_id),
        )


def recovery_only_rewrites_interrupted_rows_facts_2():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id, xmin::text AS v FROM {rs._qualified(JOBS)}")
        before = {int(r["id"]): r["v"] for r in cur.fetchall()}
    return before
