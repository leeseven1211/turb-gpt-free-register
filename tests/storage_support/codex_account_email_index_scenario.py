"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def new_schema_creates_nonunique_expression_index_and_analyzes_once_database_1():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS relation", (rs._qualified(rs.ACCOUNTS),))
        observed_1 = cur.fetchone()['relation']
    return observed_1


def setUp_database_5():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {rs._qualified(rs.ACCOUNTS)} ALTER COLUMN email SET NOT NULL")


def index_facts_database_1(schema):
    require_isolated(schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT c.oid, c.relkind, t.relname AS table_name, am.amname, "
            "i.indisunique, i.indisvalid, i.indisready, i.indnkeyatts, i.indnatts, "
            "i.indkey::text, i.indoption::text, "
            "pg_get_expr(i.indexprs, i.indrelid) AS expression, "
            "pg_get_expr(i.indpred, i.indrelid) AS predicate, "
            "pg_get_indexdef(c.oid) AS definition "
            "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "LEFT JOIN pg_index i ON i.indexrelid = c.oid "
            "LEFT JOIN pg_class t ON t.oid = i.indrelid "
            "LEFT JOIN pg_am am ON am.oid = c.relam "
            "WHERE n.nspname = %s AND c.relname = %s",
            (schema, "idx_registered_accounts_normalized_email"),
        )
        return cur.fetchone()


def expression_stats_database_1(schema):
    require_isolated(schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT attname, null_frac, n_distinct FROM pg_stats "
            "WHERE schemaname = %s AND tablename = %s",
            (schema, "idx_registered_accounts_normalized_email"),
        )
        return cur.fetchall()
