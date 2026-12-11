"""执行许可的容量检查、公平排队和原子准入。"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from psycopg.rows import dict_row


def _capacity_reasons(scopes, counts) -> list[str]:
    codes = {"global": "global_capacity", "type": "type_capacity", "batch": "batch_capacity",
             "account": "account_busy"}
    return list(dict.fromkeys(codes.get(scope["kind"], "resource_capacity") for scope in scopes
                             if counts.get((scope["kind"], scope["key"]), 0) + int(scope.get("units", 1)) > int(scope["limit"])))


def _record_request(cur, *, execution_key, task_type, batch_key, scopes, reasons=(), observed_only=False):
    from core.storage.operations import permits as repository

    cur.execute(f"""INSERT INTO {repository.postgres.qualified('operation_execution_requests')}
        (execution_key,task_type,batch_key,scopes,blocked_by,observed_only)
        VALUES (%s,%s,%s,%s::jsonb,%s::jsonb,%s)
        ON CONFLICT (execution_key) DO UPDATE SET task_type=EXCLUDED.task_type,
            batch_key=EXCLUDED.batch_key,scopes=EXCLUDED.scopes,
            blocked_by=EXCLUDED.blocked_by,
            observed_only=EXCLUDED.observed_only,seen_at=now()
        WHERE {repository.postgres.qualified('operation_execution_requests')}.observed_only IS TRUE
           OR EXCLUDED.observed_only IS FALSE""",
                (execution_key,task_type,batch_key,json.dumps(scopes),
                 json.dumps(list(dict.fromkeys(reasons))),bool(observed_only)))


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
        repository.admission_lock(conn)
        policies = policy(conn)
        if len(policies) != len(requests):
            raise ValueError("等待观察策略未覆盖全部执行")
        counts = repository.occupied(cur)
        cur.execute(f"SELECT execution_key FROM {repository.postgres.qualified('operation_execution_permits')} "
                    "WHERE execution_key=ANY(%s) AND released_at IS NULL", (keys,))
        active = {row["execution_key"] for row in cur.fetchall()}
        cur.execute(f"SELECT *,seen_at < now()-interval '15 seconds' AS renew "
                    f"FROM {repository.postgres.qualified('operation_execution_requests')} WHERE execution_key=ANY(%s)", (keys,))
        existing = {row["execution_key"]: row for row in cur.fetchall()}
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
        if cleared:
            cur.execute(f"DELETE FROM {repository.postgres.qualified('operation_execution_requests')} "
                        "WHERE execution_key=ANY(%s) AND observed_only IS TRUE", (cleared,))
        if changed:
            target = repository.postgres.qualified('operation_execution_requests')
            cur.execute(f"""INSERT INTO {target}
                (execution_key,task_type,batch_key,scopes,blocked_by,observed_only)
                SELECT execution_key,task_type,batch_key,scopes,blocked_by,TRUE
                FROM jsonb_to_recordset(%s::jsonb) AS item(execution_key text,task_type text,
                    batch_key text,scopes jsonb,blocked_by jsonb)
                ON CONFLICT(execution_key) DO UPDATE SET task_type=EXCLUDED.task_type,
                    batch_key=EXCLUDED.batch_key,scopes=EXCLUDED.scopes,
                    blocked_by=EXCLUDED.blocked_by,seen_at=now()
                WHERE {target}.observed_only IS TRUE""", (json.dumps(changed),))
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
    def table(name):
        return f"{repository.postgres.quote_identifier(target_schema)}.{repository.postgres.quote_identifier(name)}"
    connection = repository.postgres.connect(domain.database_url, row_factory=dict_row) if domain else repository.postgres.connect(row_factory=dict_row)
    with connection as conn, conn.cursor(row_factory=dict_row) as cur:
        repository.admission_lock(conn, schema=target_schema)
        cur.execute(f"INSERT INTO {table('operation_execution_dispatch_cursor')} (id) VALUES (1) ON CONFLICT DO NOTHING")
        scopes, revision, policy_blocks = policy(conn)
        repository._record_request(cur,execution_key=execution_key,task_type=task_type,batch_key=batch_key,
                        scopes=scopes)
        counts = repository.occupied(cur)
        reasons = list(policy_blocks) + repository._capacity_reasons(scopes, counts)
        cur.execute(f"SELECT 1 FROM {table('operation_execution_permits')} WHERE execution_key=%s AND released_at IS NULL", (execution_key,))
        if cur.fetchone():
            reasons.append("execution_active")
        if not reasons:
            cur.execute(f"SELECT task_type, batches FROM {table('operation_execution_dispatch_cursor')} WHERE id=1")
            cursor = cur.fetchone()
            # 失去调度器的候选仅退出公平竞争，绝不据此回收活动许可。
            cur.execute(f"""SELECT execution_key,task_type,batch_key,scopes,blocked_by
                FROM {table('operation_execution_requests')} request
                WHERE seen_at > now() - interval '5 seconds' AND observed_only IS FALSE AND NOT EXISTS (
                    SELECT 1 FROM {table('operation_execution_permits')} active
                    WHERE active.execution_key=request.execution_key AND active.released_at IS NULL)
                ORDER BY created_at,execution_key""")
            ready = [row for row in cur.fetchall() if not repository._capacity_reasons(row["scopes"], counts)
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
            cur.execute(f"UPDATE {table('operation_execution_requests')} SET blocked_by=%s::jsonb WHERE execution_key=%s", (json.dumps(list(dict.fromkeys(reasons))), execution_key))
            return {"blocked_by": list(dict.fromkeys(reasons))}
        try:
            with conn.transaction():
                claimed = claim(conn, execution_id)
                if claimed is None:
                    raise repository._ClaimRejected()
        except repository.ClaimUnavailable as exc:
            cur.execute(f"UPDATE {table('operation_execution_requests')} SET blocked_by=%s::jsonb WHERE execution_key=%s", (json.dumps([exc.code]), execution_key))
            return {"blocked_by": [exc.code]}
        except repository._ClaimRejected:
            cur.execute(f"DELETE FROM {table('operation_execution_requests')} WHERE execution_key=%s", (execution_key,))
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
                task_table = f"{repository.postgres.quote_identifier(domain.operation_schema)}.{repository.postgres.quote_identifier('operation_tasks')}"
                cur.execute(f"SELECT task_uuid FROM {task_table} WHERE id=%s", (claimed_data["task_id"],))
                task_row = cur.fetchone()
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
        cur.execute(f"""INSERT INTO {table('operation_execution_permits')}
            (permit_id,execution_key,execution_id,run_id,task_type,owner,policy_revision,metadata)
            VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s,%s::jsonb)""",
                    (permit_id, execution_key, execution_id, run_id, task_type, json.dumps(dict(owner)), revision, json.dumps(dict(metadata))))
        for scope in scopes:
            cur.execute(f"INSERT INTO {table('operation_execution_permit_scopes')} (permit_id,scope_kind,scope_key,units,limit_snapshot) VALUES (%s,%s,%s,%s,%s)", (permit_id, scope["kind"], scope["key"], int(scope.get("units", 1)), int(scope["limit"])))
        cur.execute(f"""UPDATE {table('operation_execution_dispatch_cursor')}
            SET task_type=%s,batches=batches || %s::jsonb WHERE id=1""",
                    (task_type, json.dumps({task_type: batch_key})))
        cur.execute(f"DELETE FROM {table('operation_execution_requests')} WHERE execution_key=%s", (execution_key,))
        return {"permit_id": permit_id, "execution_id": execution_id, "policy_revision": revision,
                "claimed_run": dict(claimed), "blocked_by": [],
                "settlement_ticket": repository._freeze_ticket(settlement_ticket) if settlement_ticket else None,
                "settlement_domain": settlement_domain}
