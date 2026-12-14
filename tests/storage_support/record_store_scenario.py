"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS
from tests.storage_support.isolation import require_isolated


def sparse_field_is_not_materialised_as_column_database_2(schema):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema = %s AND table_name = %s",
            (schema, ACCOUNTS.name),
        )
        columns = {r["column_name"] for r in cur.fetchall()}
    return columns


def generated_account_facets_follow_json_updates_database_4(acc_id):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT account_has_access_token, account_has_password, "
            f"account_totp_enabled, account_deactivation_detected "
            f"FROM {rs._qualified(ACCOUNTS)} WHERE id = %s",
            (acc_id,),
        )
        observed_1 = tuple(cur.fetchone().values())
    return observed_1


def registration_jobs_have_normalized_email_index_database_2(schema):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT indexdef FROM pg_indexes WHERE schemaname = %s AND indexname = %s",
            (schema, "idx_registration_jobs_normalized_email_id"),
        )
        definition = cur.fetchone()
    return definition


def v5_upgrades_existing_v4_tables_with_job_attempt_index_database_8(schema):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        observed_1 = rs._migration_completed(conn, rs._UI_QUERY_INDEXES_R2_SCHEMA_VERSION)
        cur.execute(
            "SELECT indexdef FROM pg_indexes WHERE schemaname = %s AND indexname = %s",
            (schema, "idx_registration_jobs_attempt_id"),
        )
        observed_2 = cur.fetchone()
    return observed_1, observed_2
