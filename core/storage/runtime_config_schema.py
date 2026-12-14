"""运行配置显式写入/迁移时的建表能力。"""
from core.storage import postgres as postgres_store


def ensure_tables(conn) -> None:
    """仅显式写入/迁移入口建表；正常读取不会触发 DDL。"""
    from core.storage.runtime_config import _require_transaction, _database_errors
    _require_transaction(conn)
    postgres_store._guard_production_schema()
    with _database_errors(), conn.cursor() as cur:
        cur.execute(f"CREATE SCHEMA IF NOT EXISTS {postgres_store.quote_identifier(postgres_store.schema_name())}")
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {postgres_store.qualified('runtime_config_meta')} (
                id SMALLINT PRIMARY KEY CHECK (id = 1),
                active BOOLEAN NOT NULL DEFAULT FALSE,
                revision BIGINT NOT NULL DEFAULT 0 CHECK (revision >= 0)
            )
        """)
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {postgres_store.qualified('runtime_config_values')} (
                key TEXT PRIMARY KEY,
                value_encrypted TEXT NOT NULL,
                updated_revision BIGINT NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """)
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {postgres_store.qualified('runtime_config_history')} (
                revision BIGINT NOT NULL,
                key TEXT NOT NULL,
                old_value_encrypted TEXT,
                new_value_encrypted TEXT NOT NULL,
                source TEXT NOT NULL,
                changed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                PRIMARY KEY (revision, key)
            )
        """)
    from core.storage.orm.runtime_config import initialize_metadata
    with _database_errors():
        initialize_metadata(conn)
