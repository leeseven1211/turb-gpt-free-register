"""优惠 v6 快照历史函数及独立事实观测。"""
from core.storage import postgres, records as rs
from tests.storage_support.isolation import require_isolated


def prepare_prior_presence_function():
    require_isolated()
    accounts = rs._qualified(rs.ACCOUNTS)
    migrations = postgres.qualified(rs._SCHEMA_MIGRATIONS)
    presence_fn = postgres.qualified("project_account_snapshot_presence")
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_get_functiondef(%s::regprocedure) AS definition", (f"{presence_fn}(jsonb)",))
        old_function = cur.fetchone()["definition"]
        # 重现 v6：缺失字段的 <> 比较产生 NULL，完整三套餐旁的坏条目未被排除。
        for corrected, original in (
            ("jsonb_typeof(e->'plan') IS DISTINCT FROM 'string'", "jsonb_typeof(e->'plan') <> 'string'"),
            ("jsonb_typeof(e->'kind') IS DISTINCT FROM 'string'", "jsonb_typeof(e->'kind') <> 'string'"),
            ("e->>'kind' IS DISTINCT FROM 'none'", "e->>'kind' <> 'none'"),
        ):
            old_function = old_function.replace(corrected, original)
        cur.execute(old_function)
        cur.execute(f"DELETE FROM {migrations} WHERE version > 6")


def snapshot_rows():
    require_isolated()
    accounts = rs._qualified(rs.ACCOUNTS)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id, account_snapshot_presence AS presence, ctid::text AS row_version, xmin::text AS transaction_version, "
            f"data::text AS data_text, to_jsonb(a) - 'account_snapshot_presence' AS facts FROM {accounts} a",
        )
        return {row["id"]: row for row in cur.fetchall()}



def ensure_record_schema():
    require_isolated()
    with rs._connect() as connection:
        rs.ensure_record_schema(connection)


def v7_migration_record():
    require_isolated()
    with rs._connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"SELECT 1 FROM {postgres.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version = 7")
        return cursor.fetchone()
