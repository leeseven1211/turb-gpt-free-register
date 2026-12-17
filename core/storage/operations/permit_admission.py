"""执行许可的容量检查、公平排队和原子准入。"""
from __future__ import annotations
from datetime import timedelta
from sqlalchemy import delete, exists, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit, ExecutionScope as Scope, ExecutionRequest as Request, ExecutionDispatchCursor as Cursor
from core.storage.orm.operation_entities import OperationTask as Task

import json
from collections.abc import Callable, Mapping
from typing import Any

from psycopg.rows import dict_row


def _capacity_reasons(scopes, counts) -> list[str]:
    codes = {"global": "global_capacity", "type": "type_capacity", "batch": "batch_capacity",
             "account": "account_busy"}
    return list(dict.fromkeys(codes.get(scope["kind"], "resource_capacity") for scope in scopes
                             if counts.get((scope["kind"], scope["key"]), 0) + int(scope.get("units", 1)) > int(scope["limit"])))


def _admission_usage(conn, execution_key, schema):
    """在同一快照内复核作用域占用与执行身份。无作用域的活动许可也会阻止重复领取。"""
    rows = entities.rows(
        conn, select(
            Scope.scope_kind, Scope.scope_key, func.sum(Scope.units).label("occupied"),
            func.bool_or(Permit.execution_key == execution_key).label("active"),
        ).select_from(Permit).outerjoin(Scope, Scope.permit_id == Permit.permit_id)
        .where(Permit.released_at.is_(None)).group_by(Scope.scope_kind, Scope.scope_key),
        permit_schema=schema,
    )
    counts = {(row["scope_kind"], row["scope_key"]): int(row["occupied"]) for row in rows
              if row["scope_kind"] is not None}
    return counts, any(row["active"] for row in rows)


def _fairness_cursor(conn, schema):
    """初始化时已建游标，仅在历史数据或重置后缺行时补建。"""
    statement = select(Cursor.task_type, Cursor.batches).where(Cursor.id == 1)
    row = entities.first(conn, statement, permit_schema=schema)
    if row is not None:
        return row
    entities.change(conn, insert(Cursor).values(id=1).on_conflict_do_nothing(), permit_schema=schema)
    return entities.first(conn, statement, permit_schema=schema)


def _record_request(cur, *, execution_key, task_type, batch_key, scopes, reasons=(), observed_only=False,
                    permit_schema=None):
    statement = insert(Request).values(execution_key=execution_key, task_type=task_type, batch_key=batch_key,
        scopes=json.loads(json.dumps(scopes)), blocked_by=list(dict.fromkeys(reasons)), observed_only=bool(observed_only))
    entities.change(cur.connection, statement.on_conflict_do_update(index_elements=[Request.execution_key],
        set_={**{key: getattr(statement.excluded, key) for key in
        ('task_type', 'batch_key', 'scopes', 'blocked_by', 'observed_only')}, 'seen_at': func.now()},
        where=or_(Request.observed_only.is_(True), statement.excluded.observed_only.is_(False))),
        permit_schema=permit_schema)


def _write_observations(conn, changed, cleared):
    """按执行键升序加写锁；连续提示保留集合写入，删除与更新共同排序。"""
    def upsert(rows):
        if not rows:
            return
        source = entities.recordset(json.loads(json.dumps(rows)), text='execution_key task_type batch_key',
                                    json_fields='scopes blocked_by')
        statement = insert(Request).from_select(
            ['execution_key', 'task_type', 'batch_key', 'scopes', 'blocked_by', 'observed_only'],
            select(source.c.execution_key, source.c.task_type, source.c.batch_key, source.c.scopes,
                   source.c.blocked_by, literal(True)).order_by(source.c.execution_key.collate('C')),
            include_defaults=False,
        )
        entities.change(conn, statement.on_conflict_do_update(index_elements=[Request.execution_key],
            set_={**{key: getattr(statement.excluded, key) for key in ('task_type', 'batch_key', 'scopes', 'blocked_by')},
                  'seen_at': func.now()}, where=Request.observed_only.is_(True)))

    writes = {row['execution_key']: row for row in changed}
    writes.update((key, None) for key in cleared)
    pending = []
    for key, row in sorted(writes.items()):
        if row is not None:
            pending.append(row)
            continue
        upsert(pending)
        pending = []
        entities.change(conn, delete(Request).where(Request.execution_key == key, Request.observed_only.is_(True)))
    upsert(pending)


def observe_waiting_many(requests: list[dict], *, policy: Callable[[Any], list[tuple[list[dict], int, list[str]]]]) -> list[dict]:
    """一次只读容量快照观察有界候选；仅原因变化或15秒续期才集合写入。"""
    from core.storage.operations import permits as repository

    if not requests:
        return []
    repository.ensure_tables()
    keys = [str(item["execution_key"]) for item in requests]
    if len(keys) != len(set(keys)):
        raise ValueError("同一次等待观察的执行标识不能重复")
    with repository.postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        policies = policy(conn)
        if len(policies) != len(requests):
            raise ValueError("等待观察策略未覆盖全部执行")
        counts = repository.occupied(cur)
        entity_rows = entities.rows(conn, select(Permit.execution_key).where(
            entities.any_values(Permit.execution_key, keys), Permit.released_at.is_(None)))
        active = {row["execution_key"] for row in entity_rows}
        entity_rows = entities.rows(conn, select(*entities.columns(Request),
            (Request.seen_at < func.now() - timedelta(seconds=15)).label('renew')).where(entities.any_values(Request.execution_key, keys)))
        existing = {row["execution_key"]: row for row in entity_rows}
        changed, cleared, results = [], [], []
        for request, (scopes, _revision, blocks) in zip(requests, policies):
            key = str(request["execution_key"])
            previous = existing.get(key)
            if key in active:
                if previous and previous["observed_only"]:
                    cleared.append(key)
                results.append({"blocked_by": ["execution_active"]})
                continue
            reasons = list(dict.fromkeys([*blocks, *repository._capacity_reasons(scopes, counts)])) or ["executor_capacity"]
            row = {"execution_key": key, "task_type": request["task_type"],
                   "batch_key": str(request.get("batch_key") or ""), "scopes": scopes,
                   "blocked_by": reasons}
            # 实际准入请求的公平身份、账号阻塞及seen_at均不能被纯观察改写。
            if not previous or (previous["observed_only"] and
                    (previous["renew"] or any(previous[field] != value for field, value in row.items()))):
                changed.append(row)
            results.append({"blocked_by": reasons})
        _write_observations(conn, changed, cleared)
        return results


def observe_waiting(*, execution_key: str, task_type: str, batch_key: str, metadata: Mapping,
                    policy: Callable[[Any], tuple[list[dict], int, list[str]]]) -> dict:
    """单项兼容入口与集合观察使用同一事实和去抖规则。"""
    from core.storage.operations import permits as repository

    return repository.observe_waiting_many([dict(execution_key=execution_key,task_type=task_type,
        batch_key=batch_key,metadata=dict(metadata))], policy=lambda conn: [policy(conn)])[0]


def try_admit(*, execution_key: str, task_type: str, execution_id: str, run_id: int | None,
              batch_key: str, owner: Mapping[str, Any], metadata: Mapping[str, Any],
              policy: Callable[[Any], tuple[list[dict], int, list[str]]],
              claim: Callable[[Any, str], Mapping | None]) -> dict[str, Any]:
    """多维检查、持久公平游标、业务认领和许可在同一连接提交。"""
    from core.storage.operations import permits as repository

    metadata = dict(metadata)
    metadata.pop("settlement_ticket", None)  # Reserved repository-owned identity.
    participates = repository._participates_settlement(execution_key, task_type, metadata)
    domain = repository._settlement_domain() if participates else None
    repository.ensure_tables()
    target_schema = domain.permit_schema if domain else repository.postgres.schema_name()
    connection = repository.postgres.connect(domain.database_url, row_factory=dict_row) if domain else repository.postgres.connect(row_factory=dict_row)
    with connection as conn, conn.cursor(row_factory=dict_row) as cur:
        repository.admission_lock(conn, schema=target_schema)
        scopes, revision, policy_blocks = policy(conn)
        counts, active_key = _admission_usage(conn, execution_key, target_schema)
        reasons = list(policy_blocks) + repository._capacity_reasons(scopes, counts)
        if active_key:
            reasons.append("execution_active")
        # 容量拒绝一次写入最终等待原因。可竞争时仍先登记本请求，再按原游标裁决。
        repository._record_request(cur, execution_key=execution_key, task_type=task_type, batch_key=batch_key,
                                   scopes=scopes, reasons=reasons, permit_schema=target_schema)
        if reasons:
            return {"blocked_by": list(dict.fromkeys(reasons))}
        cursor = _fairness_cursor(conn, target_schema)
        # 失去调度器的候选仅退出公平竞争，绝不据此回收活动许可。
        active = exists(select(Permit.permit_id).where(Permit.execution_key == Request.execution_key, Permit.released_at.is_(None)))
        entity_rows = entities.rows(conn, select(Request.execution_key, Request.task_type, Request.batch_key, Request.scopes,
            Request.blocked_by).where(Request.seen_at > func.now() - timedelta(seconds=5), Request.observed_only.is_(False),
            ~active).order_by(Request.created_at, Request.execution_key), permit_schema=target_schema)
        ready = [row for row in entity_rows if not repository._capacity_reasons(row["scopes"], counts)
                 and (row["execution_key"] == execution_key or not set(row["blocked_by"]) & {"account_busy", "not_claimable", "batch_paused"})]
        types = sorted({row["task_type"] for row in ready})
        last_type = str(cursor["task_type"] or "")
        next_type = next((item for item in types if item > last_type), types[0] if types else task_type)
        if task_type != next_type:
            reasons.append("fairness_turn")
        else:
            batches = sorted({row["batch_key"] for row in ready if row["task_type"] == task_type})
            last_batch = str((cursor["batches"] or {}).get(task_type, ""))
            next_batch = next((item for item in batches if item > last_batch), batches[0] if batches else batch_key)
            if batch_key != next_batch:
                reasons.append("fairness_turn")
        if reasons:
            entities.change(conn, update(Request).where(Request.execution_key == execution_key).values(
                blocked_by=list(dict.fromkeys(reasons))), permit_schema=target_schema)
            return {"blocked_by": list(dict.fromkeys(reasons))}
        try:
            with conn.transaction():
                claimed = claim(conn, execution_id)
                if claimed is None:
                    raise repository._ClaimRejected()
        except repository.ClaimUnavailable as exc:
            entities.change(conn, update(Request).where(Request.execution_key == execution_key).values(
                blocked_by=[exc.code]), permit_schema=target_schema)
            return {"blocked_by": [exc.code]}
        except repository._ClaimRejected:
            entities.change(conn, delete(Request).where(Request.execution_key == execution_key), permit_schema=target_schema)
            return {"blocked_by": ["not_claimable"]}
        permit_id = repository.uuid.uuid4().hex
        settlement_ticket = None
        settlement_domain = domain
        if participates:
            claimed_data = dict(claimed)
            if not claimed_data.get("run_uuid") or not claimed_data.get("task_id"):
                raise ValueError("participating execution requires original Run and Task identity")
            task_uuid = claimed_data.get("task_uuid")
            if not task_uuid:
                entity_row = entities.first(conn, select(Task.task_uuid).where(Task.id == claimed_data["task_id"]),
                    operation_schema=domain.operation_schema)
                task_row = entity_row
                task_uuid = task_row["task_uuid"] if task_row else None
            if not task_uuid:
                raise ValueError("participating execution requires original Task UUID")
            # Ticket is created inside the same claim+permit transaction and
            # contains only immutable technical identity, never credentials.
            ticket_id = repository.uuid.uuid4().hex
            settlement_ticket = {
                "version": 1,
                "ticket_id": ticket_id,
                "domain_id": settlement_domain.domain_id,
                "operation_schema": settlement_domain.operation_schema,
                "permit_schema": settlement_domain.permit_schema,
                "task_id": claimed_data.get("task_id"),
                "task_uuid": task_uuid,
                "run_id": claimed_data.get("id", run_id),
                "run_uuid": claimed_data.get("run_uuid"),
                "execution_id": execution_id,
                "permit_id": permit_id,
                "execution_key": str(execution_key),
                "owner": dict(owner),
            }
            metadata = {**dict(metadata), "settlement_ticket": settlement_ticket}
        entities.change(conn, insert(Permit).values(permit_id=permit_id, execution_key=execution_key, execution_id=execution_id,
            run_id=run_id, task_type=task_type, owner=json.loads(json.dumps(dict(owner))), policy_revision=revision,
            metadata_payload=json.loads(json.dumps(dict(metadata)))), permit_schema=target_schema)
        if scopes:
            granted = [
                dict(permit_id=permit_id, scope_kind=scope["kind"], scope_key=scope["key"],
                     units=int(scope.get("units", 1)), limit_snapshot=int(scope["limit"]))
                for scope in scopes
            ]
            entities.change(conn, insert(Scope).values(granted), permit_schema=target_schema)
        # 仍在同一准入锁内，同类型同批连续获准时游标不移动。
        if cursor["task_type"] != task_type or (cursor["batches"] or {}).get(task_type) != batch_key:
            entities.change(conn, update(Cursor).where(Cursor.id == 1).values(task_type=task_type,
                batches=Cursor.batches.op('||')({task_type: batch_key})), permit_schema=target_schema)
        entities.change(conn, delete(Request).where(Request.execution_key == execution_key), permit_schema=target_schema)
        return {"permit_id": permit_id, "execution_id": execution_id, "policy_revision": revision,
                "claimed_run": dict(claimed), "blocked_by": [],
                "settlement_ticket": repository._freeze_ticket(settlement_ticket) if settlement_ticket else None,
                "settlement_domain": settlement_domain}
