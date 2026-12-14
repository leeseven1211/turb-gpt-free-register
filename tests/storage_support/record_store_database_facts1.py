"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS, JOBS, OUTLOOK_POOL
from tests.storage_support.isolation import require_isolated


def generated_account_facets_follow_json_updates_facts_1(acc_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT account_has_access_token, account_has_password, account_totp_enabled, account_deactivation_detected FROM {rs._qualified(ACCOUNTS)} WHERE id = %s",
            (acc_id,),
        )
        observed_1 = tuple(cur.fetchone().values())
    return observed_1


def v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_facts_2(account_id):
    from core.storage.accounts import promotion_offers

    require_isolated()
    offers = rs.postgres_store.qualified(promotion_offers.TABLE_NAME)
    with rs._connect() as conn, conn.cursor() as cur:
        observed_1 = rs._migration_completed(conn, rs._PROMOTION_OFFERS_SCHEMA_VERSION)
        cur.execute(f"SELECT kind FROM {offers} WHERE account_id = %s", (account_id,))
        observed_2 = cur.fetchone()["kind"]
    return observed_1, observed_2


def v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index_facts_3(account_id, case_schema, job_id):
    require_isolated()
    accounts = rs._qualified(ACCOUNTS)
    jobs = rs._qualified(JOBS)
    with rs._connect() as conn, conn.cursor() as cur:
        observed_1 = rs._migration_completed(conn, rs._UI_QUERY_COLUMNS_SCHEMA_VERSION)
        cur.execute(
            f"SELECT account_totp_setup_pending, account_registration_region, account_user_name, account_note, account_has_plan_snapshot FROM {accounts} WHERE id = %s",
            (account_id,),
        )
        observed_2 = tuple(cur.fetchone().values())
        cur.execute(f"SELECT job_requested_status, job_registration_driver FROM {jobs} WHERE id = %s", (job_id,))
        observed_3 = tuple(cur.fetchone().values())
        cur.execute(
            "SELECT indexdef FROM pg_indexes WHERE schemaname = %s AND indexname = %s",
            (case_schema, "idx_registered_accounts_archived_account_registration_region_id"),
        )
        observed_4 = cur.fetchone()
    return observed_1, observed_2, observed_3, observed_4


def v5_upgrades_existing_v4_tables_with_job_attempt_index_facts_4():
    require_isolated()
    migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
    attempt_index = rs.postgres_store.qualified("idx_registration_jobs_attempt_id")
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP INDEX IF EXISTS {attempt_index}")
        cur.execute(f"DELETE FROM {migrations} WHERE version >= %s", (rs._UI_QUERY_INDEXES_R2_SCHEMA_VERSION,))


def history_table_without_identity_sequence_does_not_block_init_facts_5():
    require_isolated()
    table = rs._qualified(OUTLOOK_POOL)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
        cur.execute(f"CREATE TABLE {table} (id BIGINT PRIMARY KEY, data JSONB NOT NULL DEFAULT '{{}}'::jsonb)")
