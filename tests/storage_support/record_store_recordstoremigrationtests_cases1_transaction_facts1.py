"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS
from core.storage.accounts import promotion_offers
from tests.storage_support.isolation import require_isolated


def v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_facts_1():
    require_isolated()
    accounts = rs.postgres_store.qualified(ACCOUNTS.name)
    offers = rs.postgres_store.qualified(promotion_offers.TABLE_NAME)
    migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TRIGGER sync_account_promotion_offers ON {accounts}")
        cur.execute(f"DROP TABLE {offers}")
        cur.execute(f"DELETE FROM {migrations} WHERE version >= %s", (rs._PROMOTION_OFFERS_SCHEMA_VERSION,))
        cur.execute(
            f"INSERT INTO {accounts} (email, created_at, updated_at, plus_promo_kind) VALUES ('fail-backfill@example.test', '', '', 'free_trial') RETURNING id"
        )
        account_id = cur.fetchone()["id"]
    return account_id
