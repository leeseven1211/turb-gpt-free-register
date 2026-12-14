"""领取和延期已有执行代际。"""
from __future__ import annotations

import uuid
from collections.abc import Mapping
from contextlib import nullcontext
from typing import Any
from core.storage import records as record_store
from core.operations import run_log as task_run_log
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations.runtime_terminal_evidence import _finish_deactivated_before_execution
from core.storage.operations.remote_checkpoint_fence import _remote_checkpoint_fence

def claim_run(run_id: int, *, execution_id: str, worker_pid: int, conn=None) -> dict | None:
    """仅一个进程能把 queued attempt 原子认领为 running。"""
    if conn is None:
        _schema.init_operation_schema()
    external_connection = conn is not None
    blocked_before_execution = False
    result: dict | None = None
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur, bulk_execution.fact_update(bulk_fact_work(conn), int(run_id), claim=True):
        cur.execute(
            f"""
            SELECT * FROM {_common._table('operation_runs')}
            WHERE id=%s AND status='queued' AND cancel_requested_at IS NULL
              AND (next_attempt_at IS NULL OR next_attempt_at <= now())
            FOR UPDATE
            """,
            (int(run_id),),
        )
        run = cur.fetchone()
        if not run:
            return None
        account_id = int(run.get("account_id") or 0)
        if account_id:
            # 准入事务内核验账号互斥，不能认领后才在 worker 中等待账号资源。
            cur.execute(f"""SELECT lease.run_id FROM {_common._table('account_operation_leases')} lease
                WHERE lease.account_id=%s AND lease.resource_family=%s AND lease.run_id<>%s
                  AND (lease.expires_at > now() OR EXISTS (
                      SELECT 1 FROM {_common._permit_table()} p
                      WHERE p.run_id=lease.run_id AND p.released_at IS NULL))""",
                        (account_id, str(run.get("resource_family") or "openai_interactive"), int(run_id)))
            if cur.fetchone():
                from core.storage.operations.permits import ClaimUnavailable

                raise ClaimUnavailable("account_busy")
        account = (
            record_store.get_row(
                record_store.ACCOUNTS,
                account_id,
                conn=conn,
                for_update=True,
            )
            if account_id else None
        )
        if _common._account_is_deactivated(account):
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')}
                SET status='settling', execution_id=%s, worker_pid=%s,
                    next_attempt_at=NULL,
                    started_at=COALESCE(started_at, now()), heartbeat_at=now(), progress_stage='preflight'
                WHERE id=%s AND status='queued'
                """,
                (str(execution_id), int(worker_pid), int(run_id)),
            )
            cur.execute(
                f"""
                UPDATE {_common._table('operation_tasks')}
                SET status='settling', current_stage='preflight', updated_at=now()
                WHERE id=%s
                """,
                (int(run["task_id"]),),
            )
            blocked_before_execution = True
            if external_connection:
                cur.execute(f"""SELECT r.*,t.task_type,t.email_snapshot,t.trigger,t.parent_task_id
                    FROM {_common._table('operation_runs')} r JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
                    WHERE r.id=%s""", (int(run_id),))
                result = _common._row(dict(cur.fetchone())) or {}
                result["_deactivated_before_execution"] = True
        else:
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')}
                SET status='running', execution_id=%s, worker_pid=%s,
                    next_attempt_at=NULL,
                    started_at=COALESCE(started_at, now()), heartbeat_at=now(), progress_stage='preflight'
                WHERE id=%s AND status='queued' AND cancel_requested_at IS NULL
                RETURNING *
                """,
                (str(execution_id), int(worker_pid), int(run_id)),
            )
            run = cur.fetchone()
            if not run:
                return None
            cur.execute(
                f"""
                UPDATE {_common._table('operation_tasks')}
                SET status='running', current_stage='preflight', updated_at=now()
                WHERE id=%s
                """,
                (int(run["task_id"]),),
            )
            event_uuid = uuid.uuid4().hex
            cur.execute(
                f"""
                INSERT INTO {_common._table('operation_events')} (
                    event_uuid, task_id, run_id, source_system, source_id,
                    level, stage, event_type, message, detail
                ) VALUES (%s,%s,%s,%s,%s,'INFO','queued','run.running','任务开始执行','{{}}'::jsonb)
                """,
                (
                    event_uuid, int(run["task_id"]), int(run_id),
                    str(run.get("source_system") or "native_operations"), event_uuid,
                ),
            )
            cur.execute(
                f"""
                SELECT r.*, t.task_type, t.email_snapshot, t.trigger, t.parent_task_id
                FROM {_common._table('operation_runs')} r
                JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
                WHERE r.id=%s
                """,
                (int(run_id),),
            )
            result = _common._row(dict(cur.fetchone())) or {}
    if external_connection:
        return result
    if blocked_before_execution:
        _finish_deactivated_before_execution(
            int(run_id),
            execution_id=str(execution_id),
        )
        return None
    if not result:
        return None
    task_run_log.append(
        result.get("log_file"), level="INFO", message="任务开始执行",
        task_id=int(result["task_id"]), run_id=int(run_id), stage="queued", event_type="run.running",
    )
    return result


def requeue_claimed_run(
    run_id: int,
    *,
    execution_id: str,
    reason: str,
    delay_seconds: float = 1.0,
    data: Mapping[str, Any] | None = None,
    stage: str = "queued",
    lease_token: str | None = None,
    settlement_intent=None, settlement_domain=None, deadline=None,
    _settlement_conn=None,
) -> dict | None:
    """Return a claimed run to the durable queue without creating an attempt.

    A handler can reach this boundary when its account lease is temporarily
    held by another worker.  The transition is guarded by the execution id,
    so a stale worker cannot put a newer claim back into ``queued``.  A cancel
    request wins over requeue and is left for the normal terminal path.
    """
    if settlement_intent is not None:
        from core.storage.operations import settlements
        if settlement_domain is None:
            raise ValueError("settlement_domain is required")
        return settlements.submit_intent(settlement_intent, domain=settlement_domain, deadline=deadline)
    if _settlement_conn is None:
        _schema.init_operation_schema()
    delay = max(0.0, min(300.0, float(delay_seconds or 0.0)))
    patch = dict(data or {})
    if any(key in patch for key in ("remote_intent", "remote_receipt")):
        raise ValueError("延期数据不能覆盖远端请求回执")
    patch.update({"last_requeue_reason": _common._text(reason, 500), "next_attempt_delay_seconds": delay})
    stage_value = _common._text(stage, 100).strip() or "queued"
    with (_common._connect() if _settlement_conn is None else nullcontext(_settlement_conn)) as conn, conn.cursor() as cur, (bulk_execution.fact_update(bulk_fact_work(conn), int(run_id)) if _settlement_conn is None else nullcontext(None)):
        cur.execute(
            f"""
            SELECT r.*, t.task_type, t.email_snapshot, t.trigger
            FROM {_common._table('operation_runs')} r
            JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE r.id=%s
            FOR UPDATE OF r
            """,
            (int(run_id),),
        )
        found = cur.fetchone()
        if not found:
            raise LookupError("执行实例不存在")
        if found.get("cancel_requested_at") is not None:
            return None
        if str(found.get("status") or "") not in {"running", "cancelling"}:
            return None
        if str(found.get("execution_id") or "") != str(execution_id):
            raise PermissionError("延期执行的 execution fence 不匹配")
        cur.execute(
            f"SELECT lease_token FROM {_common._table('account_operation_leases')} WHERE run_id=%s",
            (int(run_id),),
        )
        owned_lease = cur.fetchone()
        if lease_token is not None or owned_lease or (found.get("account_id") is not None and data is not None):
            _remote_checkpoint_fence(
                cur, int(run_id), execution_id=str(execution_id),
                lease_token=lease_token, require_lease=True,
            )
        cur.execute(
            f"""
            UPDATE {_common._table('operation_runs')}
            SET status='queued', execution_id=NULL, worker_pid=NULL,
                heartbeat_at=now(), progress_stage=%s,
                started_at=CASE WHEN %s THEN started_at ELSE NULL END,
                next_attempt_at=now() + (%s * interval '1 second'),
                data=data || %s::jsonb
            WHERE id=%s AND status IN ('running','cancelling')
              AND execution_id=%s AND cancel_requested_at IS NULL
            RETURNING *
            """,
            (
                stage_value, data is not None or stage_value != "queued",
                delay,
                _common._json(patch),
                int(run_id), str(execution_id),
            ),
        )
        row = cur.fetchone()
        if not row:
            return None
        run = dict(row)
        cur.execute(
            f"""
            UPDATE {_common._table('operation_tasks')}
            SET status='queued', current_stage=%s, updated_at=now(),
                error_category=NULL, error_code=NULL, error_message=NULL
            WHERE id=%s AND last_run_id=%s
            """,
            (stage_value, int(run["task_id"]), int(run_id)),
        )
        if owned_lease:
            cur.execute(
                f"DELETE FROM {_common._table('account_operation_leases')} WHERE run_id=%s AND lease_token=%s",
                (int(run_id), str(lease_token)),
            )
        event_uuid = uuid.uuid4().hex
        cur.execute(
            f"""
            INSERT INTO {_common._table('operation_events')} (
                event_uuid, task_id, run_id, source_system, source_id,
                level, stage, event_type, message, detail
            ) VALUES (%s,%s,%s,%s,%s,'INFO',%s,'run.requeued',%s,%s::jsonb) RETURNING id
            """,
            (
                event_uuid, int(run["task_id"]), int(run_id),
                str(run.get("source_system") or "native_operations"), event_uuid,
                stage_value,
                _common._text(f"任务暂回数据库队列：{reason}", 1400),
                _common._json({"delay_seconds": delay}),
            ),
        )
        event_id = int(cur.fetchone()["id"])
        result = _common._row(run) or {}
        result["transition_event_id"] = event_id
        result["transition_event_uuid"] = event_uuid
    if _settlement_conn is not None:
        return result
    task_run_log.append(
        result.get("log_file"), level="INFO", message=f"任务暂回数据库队列：{reason}",
        task_id=int(result["task_id"]), run_id=int(run_id), stage=stage_value,
        event_type="run.requeued",
    )
    return result
