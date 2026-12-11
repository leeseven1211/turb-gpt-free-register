"""执行许可占用、状态及历史作用域的只读查询。"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import nullcontext

from psycopg.rows import dict_row


def occupied(cur) -> dict[tuple[str, str], int]:
    from core.storage.operations import permits as repository

    cur.execute(f"""SELECT s.scope_kind, s.scope_key, SUM(s.units) AS occupied
        FROM {repository.postgres.qualified('operation_execution_permit_scopes')} s
        JOIN {repository.postgres.qualified('operation_execution_permits')} p ON p.permit_id=s.permit_id
        WHERE p.released_at IS NULL GROUP BY s.scope_kind, s.scope_key""")
    return {(row["scope_kind"], row["scope_key"]): int(row["occupied"]) for row in cur.fetchall()}


def dispatch_usage(conn) -> tuple[dict[tuple[str, str], int], set[str]]:
    """只读派发提示；同一快照读取占用和身份，最终容量仍由准入事务裁决。"""
    from core.storage.operations import permits as repository

    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"""SELECT p.execution_key, s.scope_kind, s.scope_key, s.units
            FROM {repository.postgres.qualified('operation_execution_permits')} p
            JOIN {repository.postgres.qualified('operation_execution_permit_scopes')} s USING (permit_id)
            WHERE p.released_at IS NULL""")
        counts: dict[tuple[str, str], int] = {}
        active_keys: set[str] = set()
        for row in cur.fetchall():
            key = (row["scope_kind"], row["scope_key"])
            counts[key] = counts.get(key, 0) + int(row["units"])
            active_keys.add(row["execution_key"])
    return counts, active_keys


def active_execution_keys(*, prefix: str | None = None, conn=None) -> set[str]:
    from core.storage.operations import permits as repository

    if conn is None:
        repository.ensure_tables()
    with (repository.postgres.connect() if conn is None else nullcontext(conn)) as current, current.cursor() as cur:
        cur.execute(f"SELECT execution_key FROM {repository.postgres.qualified('operation_execution_permits')} WHERE released_at IS NULL")
        keys = {row["execution_key"] if isinstance(row, Mapping) else row[0] for row in cur.fetchall()}
        return {key for key in keys if prefix is None or key.startswith(prefix)}


def active_execution_ids(*, conn=None) -> set[str]:
    from core.storage.operations import permits as repository

    if conn is None:
        repository.ensure_tables()
    with (repository.postgres.connect() if conn is None else nullcontext(conn)) as current, current.cursor() as cur:
        cur.execute(f"SELECT execution_id FROM {repository.postgres.qualified('operation_execution_permits')} WHERE released_at IS NULL")
        return {row["execution_id"] if isinstance(row, Mapping) else row[0] for row in cur.fetchall()}


def validate(permit_id: str, execution_id: str, *, schema: str | None = None, database_url: str | None = None) -> bool:
    from core.storage.operations import permits as repository

    with repository.postgres.connect(database_url) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT 1 FROM {repository._permit_table(schema)} WHERE permit_id=%s AND execution_id=%s AND released_at IS NULL", (permit_id, execution_id))
        return cur.fetchone() is not None


def status_rows() -> tuple[list[dict], list[dict], list[dict]]:
    from core.storage.operations import permits as repository

    repository.ensure_tables()
    with repository.postgres.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT * FROM {repository.postgres.qualified('operation_execution_permits')} WHERE released_at IS NULL")
        permits = list(cur.fetchall())
        cur.execute(f"SELECT s.* FROM {repository.postgres.qualified('operation_execution_permit_scopes')} s JOIN {repository.postgres.qualified('operation_execution_permits')} p ON p.permit_id=s.permit_id WHERE p.released_at IS NULL")
        scopes = list(cur.fetchall())
        cur.execute("SELECT to_regclass(%s) AS relation", (repository.postgres.qualified("operation_runs"),))
        queue_filter = ""
        if cur.fetchone()["relation"] is not None:
            queue_filter = f"""AND (execution_key NOT LIKE 'operation_run:%%' OR EXISTS (
                SELECT 1 FROM {repository.postgres.qualified('operation_runs')} run
                WHERE execution_key='operation_run:' || run.id::text
                  AND run.status='queued' AND run.cancel_requested_at IS NULL))"""
        cur.execute(f"SELECT * FROM {repository.postgres.qualified('operation_execution_requests')} WHERE seen_at > now() - interval '30 seconds' {queue_filter}")
        requests = list(cur.fetchall())
        return permits, scopes, requests


def wait_details(execution_keys: list[str], *, conn) -> dict[str, list[dict]]:
    from core.storage.operations import permits as repository

    if not execution_keys:
        return {}
    result = {}
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT execution_key,scopes,blocked_by,observed_only FROM {repository.postgres.qualified('operation_execution_requests')} WHERE execution_key=ANY(%s)", (execution_keys,))
        rows = list(cur.fetchall())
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
        cur.execute(f"SELECT task_type,batches FROM {repository.postgres.qualified('operation_execution_dispatch_cursor')} WHERE id=1")
        return dict(cur.fetchone() or {"task_type": "", "batches": {}})
