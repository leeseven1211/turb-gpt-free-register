"""固定 SQL 场景，只回传已加载的观测值。"""

import json
from core.storage import records as rs
from core.storage.records import ACCOUNTS, JOBS
from core.storage.accounts import promotion_offers
from tests.storage_support.isolation import require_isolated


def v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_facts_1():
    require_isolated()
    offers = rs.postgres_store.qualified(promotion_offers.TABLE_NAME)
    migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT version FROM {migrations} ORDER BY version")
        observed_1 = [row["version"] for row in cur.fetchall()]
        cur.execute("SELECT to_regclass(%s) AS relation", (offers,))
        observed_2 = cur.fetchone()["relation"]
    return observed_1, observed_2


def v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index_facts_2():
    require_isolated()
    accounts = rs._qualified(ACCOUNTS)
    jobs = rs._qualified(JOBS)
    migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
    region_index = rs.postgres_store.qualified("idx_registered_accounts_archived_account_registration_region_id")
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP INDEX IF EXISTS {region_index}")
        for column in rs._UI_QUERY_ACCOUNT_COLUMNS:
            cur.execute(f"ALTER TABLE {accounts} DROP COLUMN {rs.postgres_store.quote_identifier(column)}")
        for column in rs._UI_QUERY_JOB_COLUMNS:
            cur.execute(f"ALTER TABLE {jobs} DROP COLUMN {rs.postgres_store.quote_identifier(column)}")
        cur.execute(f"DELETE FROM {migrations} WHERE version >= %s", (rs._UI_QUERY_COLUMNS_SCHEMA_VERSION,))
        cur.execute(
            f"INSERT INTO {accounts} (email, created_at, updated_at, data) VALUES ('v3-legacy@example.test', '2026-11-26', '2026-11-26', %s::jsonb) RETURNING id",
            (
                json.dumps(
                    {
                        "extra_json": json.dumps({"totp_setup_pending": "YES"}),
                        "registration_proxy_region": " jp ",
                        "user_name": "历史用户",
                        "note": "历史备注",
                        "plan_last_success_result_json": {"ok": True},
                    }
                ),
            ),
        )
        account_id = cur.fetchone()["id"]
        cur.execute(
            f"INSERT INTO {jobs} (job_uuid, created_at, updated_at, data) VALUES ('v3-legacy-job', '2026-11-26', '2026-11-26', %s::jsonb) RETURNING id",
            (
                json.dumps(
                    {
                        "requested_status": " PARTIAL_SUCCESS ",
                        "config_snapshot": {"registration_driver": " Protocol_OSS_2 "},
                    }
                ),
            ),
        )
        job_id = cur.fetchone()["id"]
    return account_id, job_id
