"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def setUp_database_5(domain_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {common._table('operation_runs')} (id bigint PRIMARY KEY)")
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS {common._table('operation_schema_migrations')} "
            "(domain_id text, version integer, PRIMARY KEY(domain_id,version))"
        )
        for name in ("diagnostic", "diagnostic_updated_at", "diagnostic_revision"):
            cur.execute(f"ALTER TABLE {common._table('operation_runs')} DROP COLUMN IF EXISTS {name}")
        cur.execute(f"INSERT INTO {common._table('operation_runs')}(id) VALUES (1)")
        cur.execute(f"INSERT INTO {common._table('operation_schema_migrations')} VALUES (%s,4)", (domain_id,))


def versions_database_1(domain_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT version FROM {common._table('operation_schema_migrations')} WHERE domain_id=%s ORDER BY version",
            (domain_id,),
        )
        return [row["version"] for row in cur.fetchall()]


def diagnostic_columns_database_1(schema):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT column_name, data_type, is_nullable FROM information_schema.columns
                       WHERE table_schema=%s AND table_name='operation_runs'
                         AND column_name LIKE 'diagnostic%%' ORDER BY column_name""",
            (schema,),
        )
        return [tuple(row.values()) for row in cur.fetchall()]


def preview_verify_and_repeated_apply_preserve_old_data_and_version_database_11():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_runs')} WHERE id=1")
        observed_1 = dict(cur.fetchone())
    return observed_1


def refuses_wrong_domain_or_bad_column_definition_database_5(domain_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_schema_migrations')} SET domain_id=%s", (domain_id,))
        cur.execute(f"ALTER TABLE {common._table('operation_runs')} ADD COLUMN diagnostic_revision bigint DEFAULT 7")


def runtime_requires_marker_and_rejects_damaged_v5_database_6():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {common._table('operation_runs')} ALTER COLUMN diagnostic_revision SET DEFAULT 1")
