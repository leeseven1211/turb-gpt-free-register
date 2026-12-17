"""基础行表兼容入口，负责按 schema 协调初始化与版本迁移。"""

from __future__ import annotations

import threading
from datetime import datetime

from core.storage import postgres as postgres_store
from core.storage.account_filter_projections import password_change_expression as password_change_expression
from core.storage.task_query_context import readonly_task_query as readonly_task_query
from core.storage.record_tables import (
    TableSpec,
    ACCOUNTS,
    _ACCOUNT_PROMOTION_FILTER_SQL as _ACCOUNT_PROMOTION_FILTER_SQL,
    _ACCOUNT_PROMOTION_KIND_SQL as _ACCOUNT_PROMOTION_KIND_SQL,
    _is_deactivated as _is_deactivated,
    JOBS as JOBS,
    REGISTRATION_BATCH_EMAIL_CLAIMS as REGISTRATION_BATCH_EMAIL_CLAIMS,
    _POOL_PROMOTED as _POOL_PROMOTED,
    OUTLOOK_POOL as OUTLOOK_POOL,
    GENERIC_API_POOL as GENERIC_API_POOL,
    DOMAIN_POOL as DOMAIN_POOL,
    ICLOUD_HIDE_POOL as ICLOUD_HIDE_POOL,
    EMAIL_BUTLER_POOL as EMAIL_BUTLER_POOL,
    LOCAL_EMAIL_CLAIMS as LOCAL_EMAIL_CLAIMS,
    EMAIL_ADDRESS_ALLOCATIONS as EMAIL_ADDRESS_ALLOCATIONS,
    EMAIL_ADDRESS_GENERATION_REQUESTS as EMAIL_ADDRESS_GENERATION_REQUESTS,
    EMAIL_BUTLER_CLAIM_INTENTS as EMAIL_BUTLER_CLAIM_INTENTS,
    EMAIL_BUTLER_IMPORT_PREVIEWS as EMAIL_BUTLER_IMPORT_PREVIEWS,
    EMAIL_BUTLER_IMPORT_BATCHES as EMAIL_BUTLER_IMPORT_BATCHES,
    EMAIL_BUTLER_IMPORT_ITEMS as EMAIL_BUTLER_IMPORT_ITEMS,
    EMAIL_INBOX_PROFILES as EMAIL_INBOX_PROFILES,
    EMAIL_BUTLER_LEASE_BINDINGS as EMAIL_BUTLER_LEASE_BINDINGS,
    EMAIL_USAGE_REPORTS as EMAIL_USAGE_REPORTS,
    EMAIL_OTP_REQUESTS as EMAIL_OTP_REQUESTS,
    EMAIL_SERVICE_SYNC as EMAIL_SERVICE_SYNC,
    CODEX_CREDENTIALS as CODEX_CREDENTIALS,
    CODEX_CALLBACK_RECEIPTS as CODEX_CALLBACK_RECEIPTS,
    PROXY_LEASES as PROXY_LEASES,
    PROXY_POOL_RESOURCES as PROXY_POOL_RESOURCES,
    BROWSER_TRAFFIC as BROWSER_TRAFFIC,
    ALL_TABLES as ALL_TABLES,
    _BY_NAME as _BY_NAME,
)
from core.storage.record_schema.tables import _apply_record_schema
from core.storage.record_schema.account_functions import (
    _ensure_account_helper_functions as _ensure_account_helper_functions,
    ensure_account_snapshot_presence,
)
from core.storage.record_schema.promotion_backfill import _backfill_account_promotion_columns as _backfill_account_promotion_columns
from core.storage.record_schema.indexes import (
    _ensure_account_normalized_email_index as _ensure_account_normalized_email_index,
    _UI_QUERY_ACCOUNT_COLUMNS as _UI_QUERY_ACCOUNT_COLUMNS,
    _UI_QUERY_JOB_COLUMNS as _UI_QUERY_JOB_COLUMNS,
    _ensure_ui_query_columns,
    _UI_QUERY_R3_ACCOUNT_COLUMNS as _UI_QUERY_R3_ACCOUNT_COLUMNS,
    _ensure_ui_query_indexes_r2,
    _ensure_ui_query_r3,
    _ensure_account_original_email_index as _ensure_account_original_email_index,
    _ensure_perf_indexes,
    _ensure_snapshot_presence_null_safety,
)
from core.storage.record_rows.codec import (
    _NEVER_PERSIST as _NEVER_PERSIST,
    _jsonb_fragment as _jsonb_fragment,
    _split as _split,
    _build_set_clause as _build_set_clause,
    _merge as _merge,
    merge_row as merge_row,
    _resolve as _resolve,
)
from core.storage.record_rows.reads import (
    list_rows as list_rows,
    get_row as get_row,
    get_row_by as get_row_by,
    count_rows as count_rows,
)
from core.storage.record_rows.writes import (
    insert_row as insert_row,
    upsert_row_by as upsert_row_by,
    insert_row_if_absent as insert_row_if_absent,
    patch_row as patch_row,
    patch_row_if_version as patch_row_if_version,
    patch_rows_where as patch_rows_where,
    patch_rows_where_returning as patch_rows_where_returning,
)
from core.storage.record_rows.claims import (
    claim_row as claim_row,
    claim_next_row as claim_next_row,
    delete_rows as delete_rows,
    delete_rows_where_returning as delete_rows_where_returning,
)
from core.storage.record_rows.transactions import (
    transaction as transaction,
    advisory_xact_lock,
    lock_task_schema as lock_task_schema,
    try_advisory_xact_lock as try_advisory_xact_lock,
    try_advisory_xact_lock_shared,
    _sync_identity_cursor as _sync_identity_cursor,
    sync_identity as sync_identity,
)


_LOCK = threading.RLock()
_READY_KEY = ""
_FORCE_SCHEMA_CHECK = False
# 修改记录表定义、索引或兼容回填时递增版本。每个 schema 独立记录迁移结果。
_BASE_SCHEMA_VERSION = 1
_EMAIL_INVENTORY_SCHEMA_VERSION = 2
_PROMOTION_OFFERS_SCHEMA_VERSION = 3
_UI_QUERY_COLUMNS_SCHEMA_VERSION = 4
_UI_QUERY_INDEXES_R2_SCHEMA_VERSION = 5
_UI_QUERY_R3_SCHEMA_VERSION = 6
_SNAPSHOT_PRESENCE_NULL_SAFETY_SCHEMA_VERSION = 7
_PERF_INDEXES_SCHEMA_VERSION = 8
_ACCOUNT_FILTER_PROJECTIONS_SCHEMA_VERSION = 9
_RETIRED_FEATURES_SCHEMA_VERSION = 10
_SNAPSHOT_PRESENCE_ENCODING_SCHEMA_VERSION = 11
_TOKEN_LIFECYCLE_SCHEMA_VERSION = 12
_BATCH_EMAIL_INDEX_VERSION = 13
_SCHEMA_VERSION = _BATCH_EMAIL_INDEX_VERSION
_SCHEMA_MIGRATIONS = "record_store_schema_migrations"


def _record_schema_lock_key() -> str:
    return f"record-store-schema:{postgres_store.schema_name()}"


def _record_schema_online_gate_key() -> str:
    return f"record-store-schema-online-gate:{postgres_store.schema_name()}"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _connect():
    from psycopg.rows import dict_row
    return postgres_store.connect(row_factory=dict_row)

def _qualified(spec: TableSpec) -> str:
    return postgres_store.qualified(spec.name)

def _migration_completed(conn, version: int | None = None) -> bool:
    table = postgres_store.qualified(_SCHEMA_MIGRATIONS)
    version = _SCHEMA_VERSION if version is None else int(version)
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS migration_table", (table,))
        if cur.fetchone()["migration_table"] is None:
            return False
        cur.execute(f"SELECT 1 FROM {table} WHERE version = %s", (version,))
        return cur.fetchone() is not None

def _render_generated_sql(column_sql: str) -> str:
    return column_sql.replace("{schema}", postgres_store.quote_identifier(postgres_store.schema_name()))

def ensure_record_schema(conn) -> None:
    """Prepare record tables in the caller's transaction; its commit owns the version."""
    postgres_store._guard_production_schema()
    if not _FORCE_SCHEMA_CHECK and _migration_completed(conn):
        return
    # 在线 CONCURRENTLY 构建持有会话级排他 gate；启动迁移在进入可阻塞
    # schema 锁前只尝试共享 gate，避免等待者保留快照并与第二次扫描形成死锁。
    if not try_advisory_xact_lock_shared(conn, _record_schema_online_gate_key()):
        raise RuntimeError("邮箱库存索引在线迁移进行中，请稍后重试")
    advisory_xact_lock(conn, _record_schema_lock_key())
    # 等锁期间可能已有其他进程完成迁移，取锁后再次读取已提交的版本。
    if not _FORCE_SCHEMA_CHECK and _migration_completed(conn):
        return
    postgres_store.ensure_collection_schema(conn)
    table = postgres_store.qualified(_SCHEMA_MIGRATIONS)
    with conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {table} (version INTEGER PRIMARY KEY)")
        cur.execute(f"SELECT version FROM {table}")
        applied = {row["version"] for row in cur.fetchall()}

    base_applied_now = _BASE_SCHEMA_VERSION not in applied or (_FORCE_SCHEMA_CHECK and _SCHEMA_VERSION in applied)
    if base_applied_now:
        # 保留 reset_ready() 在版本已齐备时对旧表和序列的检查。
        with conn.cursor() as cur:
            _apply_record_schema(cur)
    if _EMAIL_INVENTORY_SCHEMA_VERSION not in applied:
        from core.storage.email.inventory_indexes import ensure_indexes
        ensure_indexes(conn, concurrent=False)
    if _PROMOTION_OFFERS_SCHEMA_VERSION not in applied:
        from core.storage.accounts.promotion_offers import ensure_schema
        ensure_schema(conn)
    if _UI_QUERY_COLUMNS_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            _ensure_ui_query_columns(cur)
    if _UI_QUERY_INDEXES_R2_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            _ensure_ui_query_indexes_r2(cur)
    if _UI_QUERY_R3_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            _ensure_ui_query_r3(cur)
    if _SNAPSHOT_PRESENCE_NULL_SAFETY_SCHEMA_VERSION not in applied:
        with conn.cursor() as cur:
            _ensure_snapshot_presence_null_safety(cur)
    if _PERF_INDEXES_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            _ensure_perf_indexes(cur)
    if _ACCOUNT_FILTER_PROJECTIONS_SCHEMA_VERSION not in applied and not base_applied_now:
        from core.storage.account_filter_projections import ensure_columns
        with conn.cursor() as cur:
            ensure_columns(cur, ACCOUNTS)

    if _RETIRED_FEATURES_SCHEMA_VERSION not in applied:
        from core.storage.retired_features import apply_retirement
        apply_retirement(conn)

    if _SNAPSHOT_PRESENCE_ENCODING_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            ensure_account_snapshot_presence(cur)

    if _TOKEN_LIFECYCLE_SCHEMA_VERSION not in applied or base_applied_now:
        from core.storage.accounts.credential_schema import ensure_schema
        with conn.cursor() as cur:
            ensure_schema(cur)

    if _BATCH_EMAIL_INDEX_VERSION not in applied or base_applied_now:
        from core.storage.record_schema.indexes import ensure_batch_email_indexes
        with conn.cursor() as cur:
            ensure_batch_email_indexes(cur)

    with conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {table} (version) VALUES (%s), (%s), (%s), (%s), (%s), (%s), (%s), "
            "(%s), (%s), (%s), (%s), (%s), (%s) ON CONFLICT DO NOTHING",
            (
                _BASE_SCHEMA_VERSION,
                _EMAIL_INVENTORY_SCHEMA_VERSION,
                _PROMOTION_OFFERS_SCHEMA_VERSION,
                _UI_QUERY_COLUMNS_SCHEMA_VERSION,
                _UI_QUERY_INDEXES_R2_SCHEMA_VERSION,
                _UI_QUERY_R3_SCHEMA_VERSION,
                _SNAPSHOT_PRESENCE_NULL_SAFETY_SCHEMA_VERSION,
                _PERF_INDEXES_SCHEMA_VERSION,
                _ACCOUNT_FILTER_PROJECTIONS_SCHEMA_VERSION,
                _RETIRED_FEATURES_SCHEMA_VERSION,
                _SNAPSHOT_PRESENCE_ENCODING_SCHEMA_VERSION,
                _TOKEN_LIFECYCLE_SCHEMA_VERSION,
                _BATCH_EMAIL_INDEX_VERSION,
            ),
        )

def init() -> None:
    """初始化记录表，按数据库 schema 持久记录已完成的版本。"""
    global _READY_KEY, _FORCE_SCHEMA_CHECK
    url = postgres_store.database_url()
    if not url:
        raise RuntimeError("record_store 需要配置可用的 DATABASE_URL")
    ready_key = f"{url}::{postgres_store.schema_name()}"
    with _LOCK:
        if _READY_KEY == ready_key:
            return
        with _connect() as conn:
            ensure_record_schema(conn)
        # 文件删除只消费上一笔已提交事务的精确清单；失败保留进度，下次启动重试。
        from core.storage.retired_features import drain_pending_files
        drain_pending_files()
        _READY_KEY = ready_key
        _FORCE_SCHEMA_CHECK = False

def reset_ready() -> None:
    """强制下次 init() 重新建表检查。切 schema 后（测试）调用。"""
    global _READY_KEY, _FORCE_SCHEMA_CHECK
    with _LOCK:
        _READY_KEY = ""
        _FORCE_SCHEMA_CHECK = True
