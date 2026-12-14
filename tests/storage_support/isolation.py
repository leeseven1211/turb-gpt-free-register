"""测试数据库生命周期；每个真实读写前独立检查隔离目标。"""
from __future__ import annotations

from core.storage import postgres


def require_isolated(schema: str | None = None) -> str:
    from tools.test_isolated import validate_test_database_url, _validate_schema

    validate_test_database_url(postgres.database_url())
    current = _validate_schema(postgres.schema_name())
    if schema is not None and _validate_schema(schema) != current:
        raise ValueError("测试 schema 与当前连接目标不一致")
    return current


def create_schema() -> None:
    require_isolated()
    postgres.reset_cache()
    postgres.ensure_schema()


def reset_cache() -> None:
    postgres.reset_cache()


def drop_schema(name: str) -> None:
    require_isolated()
    from tools.test_isolated import _validate_schema

    _validate_schema(name)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP SCHEMA IF EXISTS {postgres.quote_identifier(name)} CASCADE")


def truncate_schema(name: str) -> None:
    require_isolated(name)
    from core.storage.records import advisory_xact_lock

    # 与记录表初始化采用相同加锁顺序，避免 TRUNCATE 与后台初始化互锁。
    with postgres.connect() as conn, conn.cursor() as cur:
        advisory_xact_lock(conn, f"record-store-schema:{name}")
        cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s ORDER BY tablename", (name,))
        tables = [row[0] for row in cur.fetchall()]
        if tables:
            joined = ", ".join(
                f"{postgres.quote_identifier(name)}.{postgres.quote_identifier(table)}"
                for table in tables
            )
            cur.execute(f"TRUNCATE {joined} RESTART IDENTITY CASCADE")


def seed_legacy_records(spec, records: list[dict]) -> list[int]:
    """兼容尚未迁移的历史 self.seed；仅测试生命周期入口使用。"""
    require_isolated()
    from core.storage import records as record_store

    record_store.reset_ready()
    record_store.init()
    return [record_store.insert_row(spec, dict(row)) for row in records]
