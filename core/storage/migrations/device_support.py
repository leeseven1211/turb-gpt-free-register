"""设备迁移专用连接、身份围栏及加密配置。"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone

import psycopg
from cryptography.fernet import Fernet
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row

_REQUIRED_PROFILE_FIELDS = frozenset({
    "screen_width", "screen_height", "device_pixel_ratio",
    "hardware_concurrency", "device_memory", "js_heap_size_limit",
})
_TABLES = ("registered_accounts", "account_protocol_sessions", "account_device_profiles")
_SOURCE = "account_protocol_sessions"
_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class BackfillError(RuntimeError):
    """仅携带可公开的稳定分类，不包含连接信息或私有会话。"""

@dataclass(frozen=True)
class Config:
    database_url: str
    schema: str
    encryption_key: str
    source_instance: str
    allow_production: bool = False

def _digest(value) -> str:
    raw = value if isinstance(value, str) else json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def _utc(value: datetime) -> str:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise BackfillError("source_timestamp_invalid")
    return value.astimezone(timezone.utc).isoformat()

def _cipher(config: Config) -> Fernet:
    try:
        return Fernet(config.encryption_key.encode("ascii"))
    except (AttributeError, ValueError, UnicodeError):
        raise BackfillError("encryption_key_invalid") from None

def _connect(config: Config, *, read_only: bool):
    try:
        values = conninfo_to_dict(config.database_url)
    except psycopg.Error:
        raise BackfillError("database_configuration_invalid") from None
    if not config.source_instance.strip() or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", config.schema):
        raise BackfillError("source_scope_invalid")
    if values.get("dbname") == "turb_console" and not config.allow_production:
        raise BackfillError("production_instance_not_authorized")
    # 独立运维连接不修改生产放行环境；测试仍必须留在开发库及独立 schema。
    if "unittest" in sys.modules and (
        values.get("dbname") == "turb_console" or not config.schema.startswith("test_")
    ):
        raise BackfillError("isolated_test_database_required")
    conn = psycopg.connect(
        config.database_url, connect_timeout=5, row_factory=dict_row,
        options="-c default_transaction_read_only=on -c statement_timeout=30000 -c lock_timeout=5000",
    )
    # service、环境变量或默认数据库也可能指向生产，必须复核连接后的真实库名。
    if conn.info.dbname == "turb_console":
        if not config.allow_production:
            conn.close()
            raise BackfillError("production_instance_not_authorized")
        if "unittest" in sys.modules:
            conn.close()
            raise BackfillError("isolated_test_database_required")
    conn.read_only = read_only
    return conn

def _scope(conn, config: Config) -> str:
    row = conn.execute(
        "SELECT current_database() db, current_user username, "
        "inet_server_addr()::text server, inet_server_port() port",
    ).fetchone()
    return _digest({
        "instance": config.source_instance, "schema": config.schema,
        "connection": conninfo_to_dict(config.database_url), "actual": row,
    })

def _require_tables(conn, config: Config) -> None:
    for table in _TABLES:
        qualified = sql.Identifier(config.schema, table).as_string(conn)
        if not conn.execute("SELECT to_regclass(%s) relation", (qualified,)).fetchone()["relation"]:
            raise BackfillError("required_table_missing")


def manifest_digest(value):
    return _digest(value)


def utc_timestamp(value: datetime):
    return _utc(value)


def migration_cipher(config: Config):
    return _cipher(config)


def manifest_contract():
    return {"source": _SOURCE, "digest_pattern": _DIGEST.pattern,
            "required_profile_fields": sorted(_REQUIRED_PROFILE_FIELDS)}
