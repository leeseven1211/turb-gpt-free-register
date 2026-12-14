"""执行许可占用、状态及历史作用域的只读查询。"""
from __future__ import annotations
from datetime import timedelta
from sqlalchemy import Text, cast, exists, func, or_, select
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit, ExecutionScope as Scope, ExecutionRequest as Request, ExecutionDispatchCursor as Cursor
from core.storage.orm.operation_entities import OperationRun as Run

from collections.abc import Mapping
from contextlib import nullcontext

from psycopg.rows import dict_row


def occupied(cur) -> dict[tuple[str, str], int]:
    from core.storage.operations import permits as repository

    entity_rows = entities.rows(cur.connection, select(Scope.scope_kind, Scope.scope_key,
        func.sum(Scope.units).label('occupied')).join(Permit, Permit.permit_id == Scope.permit_id).where(
        Permit.released_at.is_(None)).group_by(Scope.scope_kind, Scope.scope_key))
    return {(row["scope_kind"], row["scope_key"]): int(row["occupied"]) for row in entity_rows}


def dispatch_usage(conn) -> tuple[dict[tuple[str, str], int], set[str]]:
    """只读派发提示；同一快照读取占用和身份，最终容量仍由准入事务裁决。"""
    from core.storage.operations import permits as repository

    with conn.cursor(row_factory=dict_row) as cur:
        entity_rows = entities.rows(conn, select(Permit.execution_key, Scope.scope_kind, Scope.scope_key, Scope.units).join(
            Scope, Scope.permit_id == Permit.permit_id).where(Permit.released_at.is_(None)))
        counts: dict[tuple[str, str], int] = {}
        active_keys: set[str] = set()
        for row in entity_rows:
            key = (row["scope_kind"], row["scope_key"])
            counts[key] = counts.get(key, 0) + int(row["units"])
            active_keys.add(row["execution_key"])
    return counts, active_keys


def active_execution_keys(*, prefix: str | None = None, conn=None) -> set[str]:
    from core.storage.operations import permits as repository

    if conn is None:
        repository.ensure_tables()
    with (repository.postgres.connect() if conn is None else nullcontext(conn)) as current, current.cursor() as cur:
        entity_rows = entities.rows(current, select(Permit.execution_key).where(Permit.released_at.is_(None)))
        keys = {row["execution_key"] if isinstance(row, Mapping) else row[0] for row in entity_rows}
        return {key for key in keys if prefix is None or key.startswith(prefix)}


def active_execution_ids(*, conn=None) -> set[str]:
    from core.storage.operations import permits as repository

    if conn is None:
        repository.ensure_tables()
    with (repository.postgres.connect() if conn is None else nullcontext(conn)) as current, current.cursor() as cur:
        entity_rows = entities.rows(current, select(Permit.execution_id).where(Permit.released_at.is_(None)))
        return {row["execution_id"] if isinstance(row, Mapping) else row[0] for row in entity_rows}


def validate(permit_id: str, execution_id: str, *, schema: str | None = None, database_url: str | None = None) -> bool:
    from core.storage.operations import permits as repository

    with repository.postgres.connect(database_url) as conn, conn.cursor() as cur:
        entity_row = entities.first(conn, select(Permit.permit_id).where(Permit.permit_id == permit_id,
            Permit.execution_id == execution_id, Permit.released_at.is_(None)), permit_schema=schema)
        return entity_row is not None


def status_rows() -> tuple[list[dict], list[dict], list[dict]]:
    from core.storage.operations import permits as repository

    repository.ensure_tables()
    with repository.postgres.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        entity_rows = entities.rows(conn, select(*entities.columns(Permit)).where(Permit.released_at.is_(None)))
        permits = list(entity_rows)
        entity_rows = entities.rows(conn, select(*entities.columns(Scope)).join(Permit, Permit.permit_id == Scope.permit_id).where(
            Permit.released_at.is_(None)))
        scopes = list(entity_rows)
        cur.execute("SELECT to_regclass(%s) AS relation", (repository.postgres.qualified("operation_runs"),))
        has_run_table = cur.fetchone()["relation"] is not None
        statement = select(*entities.columns(Request)).where(Request.seen_at > func.now() - timedelta(seconds=30))
        if has_run_table:
            queued = exists(select(Run.id).where(Request.execution_key == 'operation_run:' + cast(Run.id, Text),
                Run.status == 'queued', Run.cancel_requested_at.is_(None)))
            statement = statement.where(or_(Request.execution_key.not_like('operation_run:%'), queued))
        entity_rows = entities.rows(conn, statement, operation_schema=repository.postgres.schema_name())
        requests = list(entity_rows)
        return permits, scopes, requests


def wait_details(execution_keys: list[str], *, conn) -> dict[str, list[dict]]:
    from core.storage.operations import permits as repository

    if not execution_keys:
        return {}
    result = {}
    with conn.cursor(row_factory=dict_row) as cur:
        entity_rows = entities.rows(conn, select(Request.execution_key, Request.scopes, Request.blocked_by, Request.observed_only).where(
            entities.any_values(Request.execution_key, execution_keys)))
        rows = list(entity_rows)
        counts = repository.occupied(cur)
    codes = {"global": "global_capacity", "type": "type_capacity", "batch": "batch_capacity",
             "account": "account_busy",
             "resource": "resource_capacity", "registration_attempt": "resource_capacity"}
    for row in rows:
        details = []
        for code in row["blocked_by"]:
            matching = [scope for scope in row["scopes"] if codes.get(scope["kind"]) == code
                        and counts.get((scope["kind"], scope["key"]), 0) >= int(scope["limit"])]
            details.extend({"code": code, "scope_kind": scope["kind"], "scope_key": scope["key"],
                            "limit": scope["limit"], "occupied": counts.get((scope["kind"], scope["key"]), 0)} for scope in matching)
            if not matching and (code not in set(codes.values()) or (code == "account_busy" and not row["observed_only"])):
                details.append({"code": code})
        result[row["execution_key"]] = details
    return result


def dispatch_cursor() -> dict:
    from core.storage.operations import permits as repository

    repository.ensure_tables()
    with repository.postgres.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        entity_row = entities.first(conn, select(Cursor.task_type, Cursor.batches).where(Cursor.id == 1))
        return dict(entity_row or {"task_type": "", "batches": {}})
