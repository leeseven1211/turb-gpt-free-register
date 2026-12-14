"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from core.storage.email import inventory_indexes
from tests.storage_support.isolation import require_isolated


def existing_v1_marker_is_upgraded_without_reapplying_v1_schema_database_6():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT 1 FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version = %s",
            (rs._EMAIL_INVENTORY_SCHEMA_VERSION,),
        )
        observed_1 = cur.fetchone()
    return observed_1


def maintenance_apply_uses_real_autocommit_online_path_database_7():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT 1 FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version = 2"
        )
        observed_1 = cur.fetchone()
    return observed_1


def online_gate_makes_startup_and_second_tool_fail_fast_database_5():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT 1 FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version = 2"
        )
        observed_1 = cur.fetchone()
    return observed_1


def existing_v1_marker_is_upgraded_without_reapplying_v1_schema_database_2():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version >= %s",
            (rs._EMAIL_INVENTORY_SCHEMA_VERSION,),
        )
        for spec in inventory_indexes.INDEX_SPECS:
            cur.execute(
                f"DROP INDEX {rs.postgres_store.qualified(spec.name)}"
            )


def maintenance_apply_uses_real_autocommit_online_path_database_2():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version >= %s",
            (rs._EMAIL_INVENTORY_SCHEMA_VERSION,),
        )
        for spec in inventory_indexes.INDEX_SPECS:
            cur.execute(f"DROP INDEX {rs.postgres_store.qualified(spec.name)}")
