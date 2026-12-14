"""固定 SQL 场景，只回传已加载的观测值。"""

import json
from core.storage import records as rs
from core.storage.records import ACCOUNTS
from tests.storage_support.isolation import require_isolated


def v6_upgrades_existing_v5_tables_with_created_date_snapshot_presence_and_cover_indexes_facts_1():
    require_isolated()
    accounts = rs._qualified(ACCOUNTS)
    date_index = rs.postgres_store.qualified("idx_registered_accounts_created_date_cover")
    migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
    job_index = rs.postgres_store.qualified("idx_registration_jobs_id_status_created")
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP INDEX IF EXISTS {date_index}")
        cur.execute(f"DROP INDEX IF EXISTS {job_index}")
        for column in rs._UI_QUERY_R3_ACCOUNT_COLUMNS:
            cur.execute(f"ALTER TABLE {accounts} DROP COLUMN {rs.postgres_store.quote_identifier(column)}")
        cur.execute(f"DELETE FROM {migrations} WHERE version >= %s", (rs._UI_QUERY_R3_SCHEMA_VERSION,))
        cur.execute(
            f"INSERT INTO {accounts} (email, created_at, updated_at, data) VALUES ('v5-legacy@example.test', '2026-11-25T16:00:00Z', '2026-11-26', %s::jsonb) RETURNING id",
            (
                json.dumps(
                    {
                        "plan_last_success_result_json": {
                            "ok": True,
                            "promotion_query_snapshot": {"truncated": False},
                            "account_promotions": [
                                {"plan": "go", "kind": "none", "eligible": False},
                                {"plan": "plus", "kind": "none", "eligible": False},
                                {"plan": "team", "kind": "none", "eligible": False},
                            ],
                        }
                    }
                ),
            ),
        )
        account_id = cur.fetchone()["id"]
    return account_id
