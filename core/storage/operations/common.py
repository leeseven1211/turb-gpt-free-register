# -*- coding: utf-8 -*-
"""统一任务仓储共享连接作用域与兼容入口。此层不拥有运行态写入。"""
from __future__ import annotations

import json as json
import os
import re
import sys
import uuid as uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta as timedelta, timezone
from typing import Any as Any, Iterable

from core.accounts.password_setup.transport_diagnostics import (
    safe_password_reset_request_diagnostics as safe_password_reset_request_diagnostics,
)
from core.operations.errors import classify_task_error as classify_task_error
from core.operations.stages import (
    normalize_step_state as normalize_step_state,
    resolve_step as resolve_step,
    stage_label as stage_label,
)
from core.storage import postgres as postgres_store, records as record_store

from . import common_run_sql
from .common_run_sql import _compatibility_source_bigint_sql as _compatibility_source_bigint_sql
from .common_values import (
    account_task_store as account_task_store,
    _SECRET_PARTS as _SECRET_PARTS,
    _SAFE_PASSWORD_RECEIPT_KEYS as _SAFE_PASSWORD_RECEIPT_KEYS,
    _SAFE_REPLAY_KEYS as _SAFE_REPLAY_KEYS,
    _SAFE_REPLAY_EVIDENCE_KEYS as _SAFE_REPLAY_EVIDENCE_KEYS,
    _scrub_password_reset_request_diagnostics as _scrub_password_reset_request_diagnostics,
    _JWT_RE as _JWT_RE,
    _PROXY_RE as _PROXY_RE,
    _legacy_timestamp as _legacy_timestamp,
    _legacy_account_timestamp as _legacy_account_timestamp,
    _legacy_registration_timestamp as _legacy_registration_timestamp,
    _uuid as _uuid,
    _text as _text,
    _scrub as _scrub,
    _json as _json,
    _decode as _decode,
    _INTERNAL_GENERATED_COLUMNS as _INTERNAL_GENERATED_COLUMNS,
    _row as _row,
    _task_is_user_deleted as _task_is_user_deleted,
    _error_fields as _error_fields,
    _duration as _duration,
)
from .common_events import (
    _legacy_event_type_for_read as _legacy_event_type_for_read,
    _read_event as _read_event,
    _annotate_stage as _annotate_stage,
    _registration_progress_occurrence as _registration_progress_occurrence,
    _normalize_compatibility_event as _normalize_compatibility_event,
    _event_time_sort_key as _event_time_sort_key,
)
from .common_status import (
    _TERMINAL_STATUSES as _TERMINAL_STATUSES,
    _ACTIVE_RUN_STATUSES as _ACTIVE_RUN_STATUSES,
    _ACTIVE_RUN_STATUS_SQL as _ACTIVE_RUN_STATUS_SQL,
    _TERMINAL_STATUS_SQL as _TERMINAL_STATUS_SQL,
    _REGISTRATION_CHECKPOINTS as _REGISTRATION_CHECKPOINTS,
    _LEGACY_REGISTRATION_CHECKPOINT_MAP as _LEGACY_REGISTRATION_CHECKPOINT_MAP,
    _account_extra as _account_extra,
    _account_state as _account_state,
    _account_is_deactivated as _account_is_deactivated,
    _status as _status,
    _select_current_run as _select_current_run,
    _select_latest_run as _select_latest_run,
    _normalize_compatibility_run as _normalize_compatibility_run,
    _normalize_legacy_registration_progress_steps as _normalize_legacy_registration_progress_steps,
    _apply_current_run_projection as _apply_current_run_projection,
)


_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SCHEMA_ENV = "OPERATION_TASK_DB_SCHEMA"
_SETTLEMENT_DOMAIN = ContextVar("operation_settlement_domain", default=None)
_SETTLEMENT_DEADLINE = ContextVar("operation_settlement_deadline", default=None)
_SETTLEMENT_CONNECTION = ContextVar("operation_settlement_connection", default=None)


@contextmanager
def settlement_scope(domain, *, deadline=None, conn=None):
    """Bind the captured origin locally; never redirect other request threads."""
    inherited_deadline = postgres_store._SCOPED_DEADLINE.get()
    if inherited_deadline is not None:
        deadline = min(deadline, inherited_deadline) if deadline is not None else inherited_deadline
    tokens = [
        (postgres_store._SCOPED_DOMAIN, postgres_store._SCOPED_DOMAIN.set(domain)),
        (postgres_store._SCOPED_DEADLINE, postgres_store._SCOPED_DEADLINE.set(deadline)),
        (_SETTLEMENT_DOMAIN, _SETTLEMENT_DOMAIN.set(domain)),
        (_SETTLEMENT_DEADLINE, _SETTLEMENT_DEADLINE.set(deadline)),
        (_SETTLEMENT_CONNECTION, _SETTLEMENT_CONNECTION.set(conn)),
    ]
    try:
        yield
    finally:
        for variable, token in reversed(tokens):
            variable.reset(token)


def current_settlement_domain():
    return _SETTLEMENT_DOMAIN.get()


def _schema_name() -> str:
    domain = _SETTLEMENT_DOMAIN.get()
    value = str(domain.operation_schema if domain else os.getenv(_SCHEMA_ENV) or postgres_store.schema_name()).strip() or "public"
    if not _IDENTIFIER_RE.fullmatch(value):
        raise ValueError("OPERATION_TASK_DB_SCHEMA 不是合法 PostgreSQL schema 名称")
    return value


def _quote(value: str) -> str:
    if not _IDENTIFIER_RE.fullmatch(value):
        raise ValueError(f"非法 PostgreSQL 标识符: {value!r}")
    return f'"{value}"'


def _table(name: str) -> str:
    return f"{_quote(_schema_name())}.{_quote(name)}"


def _permit_table() -> str:
    domain = _SETTLEMENT_DOMAIN.get()
    schema = domain.permit_schema if domain is not None else postgres_store.schema_name()
    return f"{_quote(schema)}.{_quote('operation_execution_permits')}"


def _settlement_record(cur, spec: record_store.TableSpec, row_id: int, *, for_update=False):
    """Read the already initialized original record table without migrations."""
    from sqlalchemy import select
    from core.storage.orm.record_entities import entity_row, record_model
    from core.storage.orm.session import orm_session

    model = record_model(spec)
    statement = select(model).where(model.id == int(row_id))
    with orm_session(cur.connection) as session:
        entity = session.scalar(statement.with_for_update() if for_update else statement)
        return record_store.merge_row(spec, entity_row(spec, entity)) if entity is not None else None


def _settlement_account(cur, account_id: int, *, for_update=False):
    return _settlement_record(cur, record_store.ACCOUNTS, account_id, for_update=for_update)


def _connect():
    from psycopg.rows import dict_row
    from contextlib import nullcontext
    conn = _SETTLEMENT_CONNECTION.get()
    if conn is not None:
        return nullcontext(conn)
    domain = _SETTLEMENT_DOMAIN.get()
    if domain is not None:
        return postgres_store.connect(domain.database_url, row_factory=dict_row, deadline=_SETTLEMENT_DEADLINE.get())
    return postgres_store.connect(row_factory=dict_row)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _attach_admission_wait(rows: list[dict], *, conn, run_rows: bool = False) -> None:
    """等待原因来自准入器事实，不让前端推测任务失败或容量状态。"""
    from core.storage.operations import permits

    keys = {}
    for row in rows:
        if str(row.get("status") or "") not in {"queued", "pending"}:
            continue
        if row.get("source_system") == "registration_jobs":
            key = f"registration_job:{row.get('source_id')}"
        else:
            run_id = row.get("id") if run_rows else row.get("last_run_id")
            if not run_id:
                continue
            key = f"operation_run:{run_id}"
        keys[key] = row
    details = permits.wait_details(list(keys), conn=conn)
    for key, row in keys.items():
        reasons = details.get(key) or []
        if not reasons and row.get("next_attempt_at"):
            try:
                if _legacy_timestamp(row["next_attempt_at"]) > _now():
                    reasons = [{"code": "not_due"}]
            except (TypeError, ValueError):
                pass
        row["admission_wait_reasons"] = reasons
        row["admission_wait_reason"] = reasons[0]["code"] if reasons else None


# SQL 构造继续沿用本模块的表名和可替换入口。
_SQL_OWNER = sys.modules[__name__]


def _compatibility_run_status_sql(
    *, run_alias: str = "rr", registration_alias: str = "registration_job",
    account_alias: str = "account_task", completion_overlay_alias: str | None = None,
) -> str:
    """Read the source status for compatibility runs before trusting projection rows."""
    return common_run_sql._compatibility_run_status_sql(
        _SQL_OWNER,
        run_alias=run_alias,
        registration_alias=registration_alias,
        account_alias=account_alias,
        completion_overlay_alias=completion_overlay_alias,
    )


def _registration_completion_overlay_sql(
    run_alias: str, registration_alias: str, *, completion_overlay_alias: str | None = None,
) -> str:
    """注册主体终态后，已关联子任务的执行汇总优先于旧 Job 状态。"""
    return common_run_sql._registration_completion_overlay_sql(
        _SQL_OWNER, run_alias, registration_alias,
        completion_overlay_alias=completion_overlay_alias,
    )


def _completion_handoff_runs_join_sql(
    *, run_alias: str = "rr", alias: str = "completion_overlay",
) -> str:
    """利用部分索引 idx_operation_runs_completion_child 预筛交接 Run，避免全表解压 data。"""
    return common_run_sql._completion_handoff_runs_join_sql(_SQL_OWNER, run_alias=run_alias, alias=alias)


def _compatibility_created_at_sort_sql(value_sql: str) -> str:
    """将兼容来源的时间文本按原时区约定转换成排序时间。"""
    return common_run_sql._compatibility_created_at_sort_sql(_SQL_OWNER, value_sql)


def _compatibility_run_projection_sql(
    *, run_alias: str = "rr", registration_alias: str = "registration_job",
    account_alias: str = "account_task", fields: Iterable[str] | None = None,
    completion_overlay_alias: str | None = None,
) -> str:
    """Project requested source-backed fields, keeping one definition per field."""
    return common_run_sql._compatibility_run_projection_sql(
        _SQL_OWNER,
        run_alias=run_alias,
        registration_alias=registration_alias,
        account_alias=account_alias,
        fields=fields,
        completion_overlay_alias=completion_overlay_alias,
    )


def _compatibility_run_joins_sql(
    *, run_alias: str = "rr", completion_overlay_alias: str | None = None,
    use_source_bigint_col: bool = False,
    registration_table: str | None = None, account_table: str | None = None,
) -> str:
    return common_run_sql._compatibility_run_joins_sql(
        _SQL_OWNER,
        run_alias=run_alias,
        completion_overlay_alias=completion_overlay_alias,
        use_source_bigint_col=use_source_bigint_col,
        registration_table=registration_table,
        account_table=account_table,
    )
