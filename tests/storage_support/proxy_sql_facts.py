"""代理迁移、触发器故障和独立 SQL 观测，限定隔离 schema。"""
from contextlib import contextmanager
from unittest.mock import patch

import psycopg
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def correlation_columns(schema):
    require_isolated(schema)
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name, is_nullable
              FROM information_schema.columns
             WHERE table_schema = %s
               AND table_name = 'proxy_leases'
               AND column_name = ANY(%s)
            """,
            (
                schema,
                [
                    "account_id",
                    "purpose",
                    "operation_task_id",
                    "operation_run_id",
                    "registration_job_id",
                    "route_attempt_no",
                ],
            ),
        )
        columns = {row[0]: row[1] for row in cur.fetchall()}

    return columns


def install_legacy_endpoint_index():
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        index = postgres_store.qualified("uq_proxy_leases_endpoint_partial")
        table = postgres_store.qualified("proxy_leases")
        cur.execute(f"DROP INDEX {index}")
        cur.execute(f"CREATE UNIQUE INDEX uq_proxy_leases_endpoint_partial ON {table} (endpoint) "
                    "WHERE state IN ('pending', 'leased', 'recent')")


def endpoint_index_definition():
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT indexdef FROM pg_indexes WHERE schemaname = %s AND indexname = %s",
                    (postgres_store.schema_name(), "uq_proxy_leases_endpoint_partial"))
        return cur.fetchone()[0]


def install_anchor_write_failure():
    require_isolated()
    function = postgres_store.qualified("reject_test_anchor")
    table = postgres_store.qualified("proxy_leases")
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(f"CREATE FUNCTION {function}() RETURNS trigger LANGUAGE plpgsql AS $$ "
                    "BEGIN IF NEW.exit_ip = '203.0.113.9' THEN RAISE EXCEPTION '模拟新锚点写入失败'; "
                    "END IF; RETURN NEW; END $$")
        cur.execute(f"CREATE TRIGGER reject_test_anchor BEFORE UPDATE ON {table} "
                    f"FOR EACH ROW EXECUTE FUNCTION {function}()")


def clear_anchor_write_failure():
    require_isolated()
    table = postgres_store.qualified("proxy_leases")
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TRIGGER reject_test_anchor ON {table}")


class SummaryQueryCounter:
    count = 0


@contextmanager
def capture_summary_queries():
    require_isolated()
    queries = SummaryQueryCounter()
    execute = psycopg.Cursor.execute

    def trace(cursor, statement, params=None, **kwargs):
        text = str(statement)
        # ORM 聚合保留业务投影别名，避免只识别旧版手写 SQL 的大小写和引号。
        if 'SUM("total_bytes")' in text or 'total_observed_bytes' in text or "SELECT DISTINCT" in text:
            queries.count += 1
        return execute(cursor, statement, params, **kwargs)

    with patch.object(psycopg.Cursor, "execute", trace):
        yield queries
