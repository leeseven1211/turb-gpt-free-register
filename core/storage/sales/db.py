"""销售表初始化、行值映射及可复用的事务边界。"""
from __future__ import annotations

import threading
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from core.sales.errors import SalesError
from core.storage import postgres as postgres_store
from core.storage import records


_LOCK = threading.RLock()
_READY_KEYS: set[str] = set()


def _table(name: str) -> str:
    return postgres_store.qualified(name)


def _json_value(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


@contextmanager
def _tx(conn=None):
    init()
    if conn is not None:
        yield conn
        return
    with records.transaction() as own:
        yield own


def _validate_bool(name: str, value: Any) -> bool:
    if not isinstance(value, bool):
        raise SalesError("invalid_field", f"{name} 必须是布尔值")
    return value


def init() -> None:
    """在当前数据库/schema 中幂等创建销售表，并确保内置 local 来源存在。"""
    url = postgres_store.database_url()
    if not url:
        raise RuntimeError("sales_store 需要配置可用的 DATABASE_URL")
    postgres_store._guard_production_database(url)
    key = f"{url}::{postgres_store.schema_name()}"
    with _LOCK:
        if key in _READY_KEYS:
            return
        with records.transaction() as conn:
            schema = postgres_store.quote_identifier(postgres_store.schema_name())
            with conn.cursor() as cur:
                cur.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
                cur.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                    (f"sales-schema:{postgres_store.schema_name()}",),
                )
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS {_table('sales_sources')} (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        kind TEXT NOT NULL CHECK (kind IN ('local', 'remote')),
                        base_url TEXT NOT NULL DEFAULT '',
                        auth_env TEXT NOT NULL DEFAULT '',
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    )
                """)
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS {_table('sales_shops')} (
                        id BIGSERIAL PRIMARY KEY,
                        name TEXT NOT NULL,
                        platform TEXT NOT NULL DEFAULT 'liandong',
                        base_url TEXT NOT NULL DEFAULT 'https://wzyp.cn',
                        token_env TEXT NOT NULL DEFAULT '',
                        external_shop_id TEXT NOT NULL DEFAULT '',
                        enabled BOOLEAN NOT NULL DEFAULT FALSE,
                        owner_id TEXT NOT NULL DEFAULT 'local',
                        sync_interval INTEGER NOT NULL DEFAULT 60 CHECK (sync_interval > 0),
                        last_synced_at TIMESTAMPTZ,
                        error_code TEXT NOT NULL DEFAULT '',
                        error_message TEXT NOT NULL DEFAULT '',
                        archived_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    )
                """)
                cur.execute(
                    f"ALTER TABLE {_table('sales_shops')} "
                    "ADD COLUMN IF NOT EXISTS archived_at TIMESTAMPTZ"
                )
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS {_table('sales_products')} (
                        id BIGSERIAL PRIMARY KEY,
                        shop_id BIGINT NOT NULL REFERENCES {_table('sales_shops')}(id) ON DELETE CASCADE,
                        external_product_id TEXT NOT NULL,
                        goods_key TEXT NOT NULL DEFAULT '',
                        name TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'active',
                        price NUMERIC,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        UNIQUE (shop_id, external_product_id)
                    )
                """)
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS {_table('sales_items')} (
                        id BIGSERIAL PRIMARY KEY,
                        source_id TEXT NOT NULL REFERENCES {_table('sales_sources')}(id),
                        account_id BIGINT NOT NULL,
                        email TEXT NOT NULL DEFAULT '',
                        plan TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'for_sale'
                            CHECK (status IN ('for_sale', 'listed', 'sold')),
                        shop_id BIGINT REFERENCES {_table('sales_shops')}(id),
                        product_id BIGINT REFERENCES {_table('sales_products')}(id),
                        external_inventory_id TEXT NOT NULL DEFAULT '',
                        order_ref TEXT NOT NULL DEFAULT '',
                        order_amount NUMERIC,
                        currency TEXT NOT NULL DEFAULT 'CNY',
                        channel TEXT NOT NULL DEFAULT '',
                        price NUMERIC,
                        sold_at TIMESTAMPTZ,
                        paid_at TIMESTAMPTZ,
                        note TEXT NOT NULL DEFAULT '',
                        listed_at TIMESTAMPTZ,
                        archived BOOLEAN NOT NULL DEFAULT FALSE,
                        archive_pending BOOLEAN NOT NULL DEFAULT FALSE,
                        sync_status TEXT NOT NULL DEFAULT 'idle',
                        error_code TEXT NOT NULL DEFAULT '',
                        error_message TEXT NOT NULL DEFAULT '',
                        order_status TEXT NOT NULL DEFAULT '',
                        archive_owner_id TEXT NOT NULL DEFAULT '',
                        listing_binding JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                        fingerprint TEXT,
                        delivery_ciphertext TEXT,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                        UNIQUE (source_id, account_id)
                    )
                """)
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS {_table('sales_item_events')} (
                        id BIGSERIAL PRIMARY KEY,
                        item_id BIGINT NOT NULL REFERENCES {_table('sales_items')}(id) ON DELETE CASCADE,
                        event TEXT NOT NULL,
                        changes JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    )
                """)
                cur.execute(f"""
                    CREATE UNIQUE INDEX IF NOT EXISTS sales_items_fingerprint_uq
                    ON {_table('sales_items')} (fingerprint)
                    WHERE fingerprint IS NOT NULL AND fingerprint <> ''
                """)
                cur.execute(f"""
                    CREATE UNIQUE INDEX IF NOT EXISTS sales_items_inventory_uq
                    ON {_table('sales_items')} (shop_id, external_inventory_id)
                    WHERE shop_id IS NOT NULL AND external_inventory_id <> ''
                """)
                cur.execute(f"""
                    CREATE INDEX IF NOT EXISTS sales_items_status_idx
                    ON {_table('sales_items')} (status, id)
                """)
                cur.execute(f"""
                    CREATE INDEX IF NOT EXISTS sales_items_archive_pending_idx
                    ON {_table('sales_items')} (archive_pending, id)
                """)
                from sqlalchemy.dialects.postgresql import insert
                from core.storage.orm.domain_commands import execute
                from core.storage.orm.domain_entities import SalesSource
                execute(conn, insert(SalesSource).values(id="local", name="本地账号", kind="local",
                    base_url="", auth_env="", enabled=True).on_conflict_do_nothing(index_elements=[SalesSource.id]))
        _READY_KEYS.add(key)


def reset_ready() -> None:
    """清除初始化缓存，供切换测试 schema 后重新建表。"""
    with _LOCK:
        _READY_KEYS.clear()
