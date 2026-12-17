"""同次准入事务的容量及公平账本；不跨事务缓存数据库事实。"""
from datetime import timedelta
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import (
    ExecutionPermit as Permit, ExecutionScope as Scope, ExecutionRequest as Request,
    ExecutionDispatchCursor as Cursor,
)
from core.storage.operations.permit_admission import _capacity_reasons, _fairness_cursor


def _usage(conn, schema):
    rows = entities.rows(conn, select(Permit.execution_key, Scope.scope_kind, Scope.scope_key, Scope.units)
        .select_from(Permit).outerjoin(Scope, Scope.permit_id == Permit.permit_id)
        .where(Permit.released_at.is_(None)), permit_schema=schema)
    counts, active = {}, set()
    for row in rows:
        active.add(row["execution_key"])
        if row["scope_kind"] is not None:
            key = row["scope_kind"], row["scope_key"]
            counts[key] = counts.get(key, 0) + int(row["units"])
    return counts, active


def _requests(conn, requests, policies, results, *, schema):
    """一次按 C 顺序取得全部请求行锁，避免与纯观察者形成反序锁环。"""
    rows = [dict(execution_key=requests[index]["execution_key"], task_type=requests[index]["task_type"],
        batch_key=str(requests[index].get("batch_key") or ""), scopes=scopes, blocked_by=blocks)
        for index, (scopes, _revision, blocks) in policies.items()]
    rows.extend(dict(execution_key=requests[index]["execution_key"], task_type=requests[index]["task_type"],
        batch_key=str(requests[index].get("batch_key") or ""), scopes=[], blocked_by=result["blocked_by"])
        for index, result in enumerate(results) if index not in policies and result["blocked_by"])
    if rows:
        source = entities.recordset(rows, text="execution_key task_type batch_key", json_fields="scopes blocked_by")
        from sqlalchemy import literal
        statement = insert(Request).from_select(
            ["execution_key", "task_type", "batch_key", "scopes", "blocked_by", "observed_only"],
            select(source.c.execution_key, source.c.task_type, source.c.batch_key, source.c.scopes,
                source.c.blocked_by, literal(False)).order_by(source.c.execution_key.collate("C")),
            include_defaults=False)
        entities.change(conn, statement.on_conflict_do_update(index_elements=[Request.execution_key], set_={
            **{key: getattr(statement.excluded, key) for key in
               ("task_type", "batch_key", "scopes", "blocked_by", "observed_only")}, "seen_at": func.now(),
        }), permit_schema=schema)
    ready = entities.rows(conn, select(Request.execution_key, Request.task_type, Request.batch_key,
        Request.scopes, Request.blocked_by).where(Request.seen_at > func.now() - timedelta(seconds=5),
        Request.observed_only.is_(False)).order_by(Request.created_at, Request.execution_key), permit_schema=schema)
    return _fairness_cursor(conn, schema), {row["execution_key"]: row for row in ready}


def _turn(request, ready, counts, active, cursor):
    key, task_type, batch = request["execution_key"], request["task_type"], str(request.get("batch_key") or "")
    choices = [row for row in ready.values() if row["execution_key"] not in active
        and not _capacity_reasons(row["scopes"], counts)
        and (row["execution_key"] == key
             or not set(row["blocked_by"]) & {"account_busy", "not_claimable", "batch_paused"})]
    types = sorted({row["task_type"] for row in choices})
    last_type = str(cursor["task_type"] or "")
    next_type = next((item for item in types if item > last_type), types[0] if types else task_type)
    if task_type != next_type:
        return False
    batches = sorted({row["batch_key"] for row in choices if row["task_type"] == task_type})
    last_batch = str((cursor["batches"] or {}).get(task_type, ""))
    next_batch = next((item for item in batches if item > last_batch), batches[0] if batches else batch)
    return batch == next_batch


def _blocked(conn, key, reasons, ready, schema):
    entities.change(conn, update(Request).where(Request.execution_key == key).values(blocked_by=reasons),
                    permit_schema=schema)
    if key in ready:
        ready[key]["blocked_by"] = list(reasons)


def _granted(conn, request, scopes, counts, active, cursor, ready, schema):
    key, kind, batch = request["execution_key"], request["task_type"], str(request.get("batch_key") or "")
    for scope in scopes:
        identity = scope["kind"], scope["key"]
        counts[identity] = counts.get(identity, 0) + int(scope.get("units", 1))
    active.add(key)
    if cursor["task_type"] != kind or (cursor["batches"] or {}).get(kind) != batch:
        entities.change(conn, update(Cursor).where(Cursor.id == 1).values(task_type=kind,
            batches=Cursor.batches.op("||")({kind: batch})), permit_schema=schema)
        cursor["task_type"] = kind
        cursor["batches"] = {**(cursor["batches"] or {}), kind: batch}
    entities.change(conn, delete(Request).where(Request.execution_key == key), permit_schema=schema)
    ready.pop(key, None)
