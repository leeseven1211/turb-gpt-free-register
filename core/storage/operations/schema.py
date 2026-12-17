# -*- coding: utf-8 -*-
"""统一任务表结构与初始化状态。兼容入口保留额外的 Remail 初始化。"""
from __future__ import annotations

import threading
from core.storage import postgres as postgres_store, records as record_store
from core.operations import task_gateway as account_task_store
from core.storage.operations import common as _common

from . import diagnostic_schema, schema_execution_tables, schema_indexes, schema_task_tables

_LOCK = threading.RLock()


_READY_KEY = ""
_FORCE_SCHEMA_CHECK = False
# 修改统一任务表、索引或结算域结构时递增版本。
_DIAGNOSTIC_PREDECESSOR = 4
_DIAGNOSTIC_VERSION = 5
_QUEUE_VERSION = 7
_SCHEMA_VERSION = 8
# 列类型、可空性、默认值同时用于建表、窄迁移和核验。
_DIAGNOSTIC_COLUMNS = {
    "diagnostic": ("jsonb", True, None),
    "diagnostic_revision": ("bigint", False, "0"),
    "diagnostic_updated_at": ("timestamp with time zone", True, None),
}
_SCHEMA_MIGRATIONS = "operation_schema_migrations"


def _ready_key() -> tuple[str, str, str]:
    return postgres_store.database_url(), _common._schema_name(), postgres_store.schema_name()


def reset_operation_ready() -> None:
    """强制下次初始化重新检查统一任务表。"""
    global _READY_KEY, _FORCE_SCHEMA_CHECK
    with _LOCK:
        _READY_KEY = ""
        _FORCE_SCHEMA_CHECK = True
        from core.storage.operations import permits
        permits._reset_ready()
    from core.storage.operations import store as _store

    _store.clear_facet_cache()


def _migration_completed(cur, domain_id: str, version: int = _SCHEMA_VERSION) -> bool:
    table = _common._table(_SCHEMA_MIGRATIONS)
    cur.execute("SELECT to_regclass(%s) AS migration_table", (table,))
    if cur.fetchone()["migration_table"] is None:
        return False
    cur.execute(f"SELECT 1 FROM {table} WHERE domain_id = %s AND version = %s", (domain_id, version))
    return cur.fetchone() is not None


def _diagnostic_column_sql(name: str) -> str:
    type_name, nullable, default = _DIAGNOSTIC_COLUMNS[name]
    return " ".join(part for part in (
        _common._quote(name), type_name, "" if nullable else "NOT NULL",
        f"DEFAULT {default}" if default is not None else "",
    ) if part)


def _diagnostic_schema_state(cur) -> dict:
    table = _common._table("operation_runs")
    cur.execute("SELECT to_regclass(%s) IS NOT NULL AS present", (table,))
    present = cur.fetchone()["present"]
    cur.execute("""
        SELECT att.attname, format_type(att.atttypid, att.atttypmod) AS type_name,
               NOT att.attnotnull AS nullable, pg_get_expr(d.adbin, d.adrelid) AS default_expr,
               att.attgenerated, att.attidentity
        FROM pg_catalog.pg_attribute att
        LEFT JOIN pg_catalog.pg_attrdef d ON d.adrelid=att.attrelid AND d.adnum=att.attnum
        WHERE att.attrelid=to_regclass(%s) AND NOT att.attisdropped AND att.attname=ANY(%s)
    """, (table, list(_DIAGNOSTIC_COLUMNS)))
    missing = dict(_DIAGNOSTIC_COLUMNS)
    invalid = []
    for row in cur.fetchall():
        name = row["attname"]
        definition = (row["type_name"], row["nullable"], row["default_expr"])
        if definition != missing.pop(name) or row["attgenerated"] or row["attidentity"]:
            invalid.append(name)
    return {"table_present": present, "missing": list(missing), "invalid": sorted(invalid)}


def _require_diagnostic_columns(cur) -> None:
    state = _diagnostic_schema_state(cur)
    if state["table_present"] and (state["missing"] or state["invalid"]):
        columns = ", ".join(state["missing"] + state["invalid"])
        raise RuntimeError(f"任务诊断列需迁移或修复（{columns}），请核验并运行 "
                           "tools/migrations/migrate_operation_diagnostics.py --apply")


def _apply_operation_schema(cur) -> None:
    schema_task_tables.create(
        cur, common=_common, diagnostic_columns=_DIAGNOSTIC_COLUMNS,
        diagnostic_column_sql=_diagnostic_column_sql,
    )
    schema_execution_tables.create(cur, common=_common)
    schema_indexes.create(cur, common=_common, postgres_store=postgres_store, record_store=record_store)
    from core.storage.operations import settlements

    settlements.initialize_schema(cur)
    _apply_v2_read_projections(cur)


def _apply_v2_read_projections(cur) -> None:
    """补齐任务中心热读路径的窄生成列与覆盖索引，避免全表解压 JSONB。"""
    schema_indexes.apply_read_projections(cur, common=_common)


def _backfill_account_states(cur) -> None:
    cur.execute(
        f"""
        UPDATE {postgres_store.qualified(record_store.ACCOUNTS.name)} account
        SET codex_credential_state=CASE
                WHEN account.deactivated
                  OR account.codex_status='deactivated'
                  OR account.codex_credential_state='deactivated'
                THEN 'deactivated'
                WHEN account.codex_status='success' OR EXISTS (
                    SELECT 1 FROM {postgres_store.qualified(record_store.CODEX_CREDENTIALS.name)} credential
                    WHERE credential.archived IS FALSE
                      AND LOWER(COALESCE(credential.email, ''))=LOWER(account.email)
                ) THEN 'valid'
                ELSE 'none'
            END,
            codex_execution_status=COALESCE(account.codex_execution_status, 'empty'),
            codex_last_run_status=COALESCE(
                account.codex_last_run_status,
                CASE
                    WHEN account.codex_status='success' THEN 'success'
                    WHEN account.codex_status IN ('failed','stopped','deactivated','interrupted') THEN account.codex_status
                    ELSE NULL
                END
            )
        WHERE account.codex_credential_state IS NULL
           OR account.codex_execution_status IS NULL
        """
    )
    cur.execute(
        f"""
        UPDATE {postgres_store.qualified(record_store.ACCOUNTS.name)} account
        SET deactivated=(
            LOWER(COALESCE(account.data->>'account_status', ''))='deactivated'
            OR LOWER(COALESCE(account.codex_status, ''))='deactivated'
            OR LOWER(COALESCE(account.codex_credential_state, ''))='deactivated'
        )
        WHERE account.deactivated IS DISTINCT FROM (
            LOWER(COALESCE(account.data->>'account_status', ''))='deactivated'
            OR LOWER(COALESCE(account.codex_status, ''))='deactivated'
            OR LOWER(COALESCE(account.codex_credential_state, ''))='deactivated'
        )
        """
    )


def _ensure_operation_schema(domain_id: str) -> None:
    with _common._connect() as conn, conn.cursor() as cur:
        _require_diagnostic_columns(cur)
        if _migration_completed(cur, domain_id):
            diagnostic_schema.require(cur)
            if not _FORCE_SCHEMA_CHECK:
                return
        record_store.lock_task_schema(conn, _common._schema_name())
        _require_diagnostic_columns(cur)
        if _migration_completed(cur, domain_id):
            diagnostic_schema.require(cur)
            if not _FORCE_SCHEMA_CHECK:
                return
        if (_migration_completed(cur, domain_id, _DIAGNOSTIC_PREDECESSOR)
                and not _migration_completed(cur, domain_id, _DIAGNOSTIC_VERSION)):
            raise RuntimeError("任务诊断 v5 未登记，请运行 tools/migrations/migrate_operation_diagnostics.py --apply")
        if _migration_completed(cur, domain_id, _DIAGNOSTIC_VERSION):
            if not _migration_completed(cur, domain_id, diagnostic_schema.VERSION):
                raise RuntimeError("诊断修订 v6 未登记，请运行 tools/migrations/migrate_operation_diagnostic_revisions.py --apply")
            diagnostic_schema.require(cur)
        from . import projection_requests_schema, schema_batch_indexes

        if _FORCE_SCHEMA_CHECK or not _migration_completed(cur, domain_id, _QUEUE_VERSION):
            _apply_operation_schema(cur)
        projection_requests_schema.create(cur)
        schema_batch_indexes.ensure(cur)
        table = _common._table(_SCHEMA_MIGRATIONS)
        cur.execute(f"CREATE TABLE IF NOT EXISTS {table} (domain_id TEXT, version INTEGER, PRIMARY KEY (domain_id, version))")
        cur.executemany(f"INSERT INTO {table} (domain_id, version) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                        [(domain_id, version) for version in (
                            _DIAGNOSTIC_PREDECESSOR, _DIAGNOSTIC_VERSION, diagnostic_schema.VERSION, _QUEUE_VERSION, _SCHEMA_VERSION
                        )])


def init_operation_schema() -> None:
    """初始化统一任务表与结算域，并对齐历史账号状态。"""
    global _READY_KEY, _FORCE_SCHEMA_CHECK
    # 历史运行结算只能访问启动时已经初始化的原数据域。
    if _common.current_settlement_domain() is not None:
        return
    if not postgres_store.enabled():
        raise RuntimeError("统一任务存储需要配置可用的 DATABASE_URL")
    # 统一任务表仍引用账号记录和旧账号任务表。
    record_store.init()
    account_task_store.init()
    from core.storage.operations import permits

    ready_key = _ready_key()
    with _LOCK:
        if _READY_KEY == ready_key:
            return
        _ensure_operation_schema(permits._settlement_domain().domain_id)
        # 冷启动仍补齐新增记录的兼容状态，在提交统一任务表 DDL 后执行。
        with _common._connect() as conn, conn.cursor() as cur:
            record_store.advisory_xact_lock(conn, f"operation-account-backfill:{postgres_store.schema_name()}")
            _backfill_account_states(cur)
        permits.ensure_tables()
        _READY_KEY = ready_key
        _FORCE_SCHEMA_CHECK = False


def init() -> None:
    init_operation_schema()
    # Remail 意图与统一任务中心共用当前 PostgreSQL schema；建表仍是增量、幂等迁移。
    from core.storage.email import remail_orders

    remail_orders.init()


def reset_ready() -> None:
    reset_operation_ready()
    from core.storage.email import remail_orders

    remail_orders._READY_KEY = ""


__all__ = ["init", "reset_ready", "init_operation_schema", "reset_operation_ready"]
