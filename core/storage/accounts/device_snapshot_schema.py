# -*- coding: utf-8 -*-
"""设备快照表和索引；由原有初始化锁和调用方事务管理。"""
from core.storage import postgres as postgres_store, records as record_store

TABLE = "account_device_snapshots"


def create_table(conn, *, schema=None) -> None:
    schema = schema or postgres_store.schema_name()
    qualified = lambda table: f"{postgres_store.quote_identifier(schema)}.{postgres_store.quote_identifier(table)}"
    record_store.advisory_xact_lock(conn, f"account-device-snapshots:{schema}")
    with conn.cursor() as cur:
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {qualified(TABLE)} (
                id BIGSERIAL PRIMARY KEY,
                account_id BIGINT NOT NULL REFERENCES
                    {qualified('registered_accounts')}(id) ON DELETE CASCADE,
                normalized_email TEXT NOT NULL,
                capture_kind TEXT NOT NULL CHECK (capture_kind IN ('registration', 'operation')),
                registration_driver TEXT,
                profile_driver TEXT NOT NULL,
                snapshot_digest TEXT NOT NULL,
                encrypted_payload TEXT NOT NULL,
                captured_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                UNIQUE (account_id, normalized_email, capture_kind, snapshot_digest)
            )
        """)
        cur.execute(f"""
            CREATE UNIQUE INDEX IF NOT EXISTS account_device_snapshots_registration_idx
            ON {qualified(TABLE)} (account_id, normalized_email)
            WHERE capture_kind='registration'
        """)
        cur.execute(f"""
            CREATE INDEX IF NOT EXISTS account_device_snapshots_operation_idx
            ON {qualified(TABLE)} (account_id, normalized_email, id DESC)
            WHERE capture_kind='operation'
        """)
