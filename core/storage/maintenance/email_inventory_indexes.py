"""邮箱资格索引的专用连接、迁移锁与版本登记。"""
from __future__ import annotations
import psycopg
from psycopg.conninfo import conninfo_to_dict


class IndexPreparationError(RuntimeError):
    """维护工具错误，只保留稳定分类。"""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)

def _database_name(url: str) -> str:
    return str(conninfo_to_dict(str(url)).get("dbname") or "").strip()

def _connect(values: dict[str, str], *, readonly: bool = False):
    url = str(values.get("DATABASE_URL") or "").strip()
    if not url:
        raise IndexPreparationError("database_url_missing")
    from core.storage import postgres as postgres_store

    postgres_store._guard_production_database(url)
    options = "-c statement_timeout=30min -c lock_timeout=5s"
    if readonly:
        options += " -c default_transaction_read_only=on"
    return psycopg.connect(
        url,
        autocommit=True,
        connect_timeout=5,
        application_name="turb-email-inventory-indexes",
        options=options,
    )

def _validate_target(conn, values: dict[str, str]) -> None:
    from core.storage import postgres as postgres_store

    expected_database = _database_name(values["DATABASE_URL"])
    expected_schema = str(values.get("TURB_DB_SCHEMA") or "public").strip() or "public"
    with conn.cursor() as cur:
        cur.execute(
            "SELECT current_database() AS database, "
            "EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = %s) AS schema_exists",
            (expected_schema,),
        )
        row = cur.fetchone()
    current_database = row["database"] if isinstance(row, dict) else row[0]
    schema_exists = row["schema_exists"] if isinstance(row, dict) else row[1]
    if current_database != expected_database:
        raise IndexPreparationError("target_database_mismatch")
    if not schema_exists:
        raise IndexPreparationError("target_schema_missing")
    if postgres_store.schema_name() != expected_schema:
        raise IndexPreparationError("target_schema_mismatch")

def _migration_marker(conn, version: int) -> bool:
    from core.storage import postgres as postgres_store

    table = postgres_store.qualified("record_store_schema_migrations")
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (table,))
        if cur.fetchone()[0] is None:
            return False
        cur.execute(f"SELECT 1 FROM {table} WHERE version = %s", (version,))
        return cur.fetchone() is not None

def _mark_v2(conn) -> None:
    from core.storage import postgres as postgres_store

    table = postgres_store.qualified("record_store_schema_migrations")
    with conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {table} (version INTEGER PRIMARY KEY)")
        cur.execute(f"INSERT INTO {table} (version) VALUES (2) ON CONFLICT DO NOTHING")

def _session_lock(conn):
    from core.storage import postgres as postgres_store

    with conn.cursor() as cur:
        cur.execute(
            "SELECT pg_try_advisory_lock(hashtextextended(%s, 0))",
            (f"record-store-schema:{postgres_store.schema_name()}",),
        )
        row = cur.fetchone()
    return bool(row[0] if not isinstance(row, dict) else row["pg_try_advisory_lock"])

def _session_unlock(conn):
    from core.storage import postgres as postgres_store

    with conn.cursor() as cur:
        cur.execute(
            "SELECT pg_advisory_unlock(hashtextextended(%s, 0))",
            (f"record-store-schema:{postgres_store.schema_name()}",),
        )

def _try_online_gate(conn) -> bool:
    from core.storage import postgres as postgres_store

    with conn.cursor() as cur:
        cur.execute(
            "SELECT pg_try_advisory_lock(hashtextextended(%s, 0))",
            (f"record-store-schema-online-gate:{postgres_store.schema_name()}",),
        )
        row = cur.fetchone()
    return bool(row[0] if not isinstance(row, dict) else row["pg_try_advisory_lock"])

def _unlock_online_gate(conn) -> None:
    from core.storage import postgres as postgres_store

    with conn.cursor() as cur:
        cur.execute(
            "SELECT pg_advisory_unlock(hashtextextended(%s, 0))",
            (f"record-store-schema-online-gate:{postgres_store.schema_name()}",),
        )


def prepare(effective_values: dict[str, str], *, apply: bool = False) -> dict:
    from core.storage.email import inventory_indexes

    with _connect(effective_values, readonly=not apply) as conn:
        _validate_target(conn, effective_values)
        if not apply:
            return inventory_indexes.summarize_indexes(conn)
        if not _migration_marker(conn, 1):
            raise IndexPreparationError("record_schema_v1_required")
        if not _try_online_gate(conn):
            raise IndexPreparationError("schema_migration_busy")
        if not _session_lock(conn):
            _unlock_online_gate(conn)
            raise IndexPreparationError("schema_migration_busy")
        try:
            result = inventory_indexes.ensure_indexes(conn, concurrent=True, analyze=True)
            _mark_v2(conn)
        finally:
            _session_unlock(conn)
            _unlock_online_gate(conn)
        result.update({"ok": True, "schema": str(effective_values.get("TURB_DB_SCHEMA") or "public")})
        return result
