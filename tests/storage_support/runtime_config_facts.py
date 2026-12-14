"""配置加密存储的独立 SQL 断言及固定故障注入。"""
from contextlib import contextmanager
from itertools import count
from unittest.mock import patch

import psycopg
from core.storage import postgres, runtime_config as store
from tests.storage_support.isolation import require_isolated
from tests.storage_support.orm_runtime import sql_mentions_relation


def schema_presence(schema):
    require_isolated()
    from tools.test_isolated import _validate_schema
    _validate_schema(schema)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regnamespace(%s)", (schema,))
        return cur.fetchone()[0]


def encrypted_rows():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT row_to_json(t)::text FROM {postgres.qualified('runtime_config_values')} t")
        raw_current = " ".join(row[0] for row in cur.fetchall())
        cur.execute(f"SELECT row_to_json(t)::text FROM {postgres.qualified('runtime_config_history')} t")
        raw_history = " ".join(row[0] for row in cur.fetchall())
    return raw_current, raw_history


def api_key_revision_two():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT old_value_encrypted, new_value_encrypted FROM {postgres.qualified('runtime_config_history')} "
            "WHERE key = 'API_KEY' AND revision = 2"
        )
        return cur.fetchone()


def corrupt_other_value():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres.qualified('runtime_config_values')} SET value_encrypted=%s WHERE key=%s",
            ("损坏的密文", "OTHER"),
        )


def history_count():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {postgres.qualified('runtime_config_history')}")
        return cur.fetchone()[0]


def snapshot_with_commit_after_reads():
    require_isolated()
    versions = count(2)

    class CommitAfterRead(psycopg.Cursor):
        def execute(self, *args, **kwargs):
            result = super().execute(*args, **kwargs)
            # READ COMMITTED 每次读取后均提交原测试的下一代配置。
            columns = {column.name for column in self.description or ()}
            if columns.intersection({"revision", "value_encrypted"}):
                store.write_values({"A": f"version-{next(versions)}"})
            return result

    with psycopg.connect(postgres.database_url(), cursor_factory=CommitAfterRead) as reader:
        return store.read_snapshot(conn=reader, keys=iter(["A", "A", "MISSING"]))


def policy_with_commit_after_snapshot():
    require_isolated()
    from core.operations.concurrency import _policy
    read_snapshot = store.read_snapshot

    def read_then_commit(**kwargs):
        snapshot = read_snapshot(**kwargs)
        store.write_values({"GLOBAL_TASK_WORKERS": "11"})
        return snapshot

    with postgres.connect() as conn, patch.object(store, "read_snapshot", side_effect=read_then_commit):
        return _policy(conn)


def write_large_with_count(updates):
    require_isolated()
    writes = []
    history_table = postgres.qualified("runtime_config_history")
    values_table = postgres.qualified("runtime_config_values")

    class CountWrites(psycopg.Cursor):
        def execute(self, query, *args, **kwargs):
            statement = str(query)
            if statement.lstrip().startswith("INSERT") and any(
                sql_mentions_relation(statement, table) for table in (history_table, values_table)
            ):
                writes.append(statement)
            return super().execute(query, *args, **kwargs)

    with psycopg.connect(postgres.database_url(), cursor_factory=CountWrites) as conn:
        result = store.write_values(updates, conn=conn)
    return result, len(writes)


def fail_collection_write():
    require_isolated()
    values_table = postgres.qualified("runtime_config_values")

    class FailValuesWrite(psycopg.Cursor):
        def execute(self, query, *args, **kwargs):
            statement = str(query)
            if statement.lstrip().startswith("INSERT") and sql_mentions_relation(statement, values_table):
                raise RuntimeError("集合写入故障")
            return super().execute(query, *args, **kwargs)

    with psycopg.connect(postgres.database_url(), cursor_factory=FailValuesWrite) as conn:
        store.write_values({"A": "candidate", "B": "new"}, conn=conn)


@contextmanager
def unavailable_connection():
    with patch.object(postgres, "connect", side_effect=RuntimeError("private-connection-value")):
        yield
