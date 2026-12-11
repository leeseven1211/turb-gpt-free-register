"""持许可执行的精确恢复与结算凭据。"""
from __future__ import annotations

import uuid
from collections.abc import Mapping
from datetime import datetime

from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import common as _common
from core.storage.operations import projection as _projection
from core.storage.operations import runtime as _runtime


def _original_process_exited(owner: Mapping) -> bool:
    """A callback exit/old local marker cannot prove the carrier process died."""
    from core.storage.operations import permits

    process = dict(owner)
    process.pop("thread_id", None)
    if not all(process.get(key) for key in ("host_id", "pid", "process_start")):
        return False
    return permits.owner_liveness(process) == "exited"


def _recovery_result(run: Mapping) -> dict:
    """Use the existing orphan classifier; never reconstruct a lost success."""
    data = _common._decode(run.get("data")) or {}
    intent = data.get("remote_intent") or {}
    receipt_state = intent.get("receipt_state")
    if receipt_state is None:
        receipt_state = intent.get("state")
    if receipt_state is None:
        receipt_state = "started"
    unknown = intent.get("kind") == "remote_write" and receipt_state not in {"rejected", "not_submitted"}
    summary = dict(_common._decode(run.get("result_summary")) or {})
    summary["cause_code"] = summary.get("cause_code") or "worker_interrupted"
    if unknown:
        summary.update(outcome="request_unknown", reconcile_required=True,
                       execution_id=str(run.get("execution_id") or ""),
                       lease_owner=str(run.get("execution_id") or ""),
                       remote_action=intent.get("action"), remote_intent_state=receipt_state)
    else:
        summary.update(outcome="interrupted", recovery_reason="worker_restart")
    return {
        "status": "attention_required" if unknown else "interrupted",
        "result_summary": _common._scrub(summary),
        "error_message": ("执行进程已中断，当前步骤未完成回执核验" if unknown
                          else "执行进程已重启，原 attempt 中断"),
    }


def _recovery_resource_disposition(resources) -> str:
    return "cleanup_pending" if resources else "no_blocking_resources"


def _participating_ticket(row, domain):
    metadata = _common._decode(row.get("metadata")) or {}
    ticket = metadata.get("settlement_ticket")
    if not isinstance(ticket, Mapping) or ticket.get("version") != 1:
        return None
    for key, expected in (("domain_id", domain.domain_id), ("operation_schema", domain.operation_schema),
                          ("permit_schema", domain.permit_schema), ("permit_id", row.get("permit_id")),
                          ("execution_id", row.get("execution_id")), ("run_id", row.get("run_id"))):
        if not expected or str(ticket.get(key) or "") != str(expected):
            return None
    if not all(ticket.get(key) for key in ("ticket_id", "run_uuid", "task_id", "owner")):
        return None
    return dict(ticket)


def _exact_receipt(cur, ticket):
    cur.execute(f"""SELECT id FROM {_common._table('operation_settlement_receipts')}
        WHERE domain_id=%s AND permit_id=%s AND execution_id=%s AND ticket_id=%s
          AND run_id=%s AND run_uuid=%s""",
        tuple(ticket[key] for key in ("domain_id", "permit_id", "execution_id", "ticket_id", "run_id", "run_uuid")))
    return cur.fetchone()


def _recover_terminal_permit(cur, *, run, ticket, leases):
    """原进程退出后补齐终态回收证明，保留既有业务结果和终止事件。"""
    from core.storage.operations import settlements

    cur.execute(f"""SELECT id,event_uuid FROM {_common._table('operation_events')}
        WHERE run_id=%s AND task_id=%s AND event_type=%s AND event_uuid <> ''
        ORDER BY id DESC LIMIT 1""",
        (int(run["id"]), int(run["task_id"]), f"run.{run['status']}"))
    event = cur.fetchone()
    if not event:
        return 0, False
    resources = settlements._resource_snapshot(cur, int(run["id"]))
    for lease in leases:
        cur.execute(f"""DELETE FROM {_common._table('account_operation_leases')}
            WHERE run_id=%s AND lease_token=%s AND expires_at <= now()""",
            (int(run["id"]), str(lease["lease_token"])))
    settlements.write_disposition(cur, ticket=ticket, result={
        "status": str(run["status"]),
        "event_uuid": str(event["event_uuid"]), "event_id": int(event["id"]),
        "original_intent_committed": False, "recovery_reason": "worker_exit_confirmed",
        "terminal_result_preserved": True,
        "resource_disposition": _recovery_resource_disposition(resources),
        "resources": resources,
    })
    return 1, True


def _recover_participating_one(row, *, domain, stale_seconds):
    """One exact transaction; callers release only after this connection commits."""
    from core.storage.operations import permits, settlements

    permit_table = permits._permit_table(domain.permit_schema)
    ready_dependencies = []
    with _common.settlement_scope(domain):
        with _common._connect() as conn, conn.cursor() as cur:
            # Start exclusive: SHARE followed by an upgrade can deadlock two recoverers.
            cur.execute(f"""SELECT * FROM {permit_table}
                WHERE permit_id=%s AND execution_id=%s AND released_at IS NULL
                FOR UPDATE SKIP LOCKED""", (row["permit_id"], row["execution_id"]))
            locked = cur.fetchone()
            if not locked:
                return 0, False
            ticket = _participating_ticket(locked, domain)
            if ticket is None or not _original_process_exited(ticket["owner"]):
                return 0, False
            # Receipts and independent dispositions take precedence even if the
            # same Run has already moved to a newer execution or terminal state.
            if _exact_receipt(cur, ticket):
                return 0, True
            disposition = settlements.read_disposition(ticket, domain=domain, conn=conn)
            if disposition:
                if disposition["result"].get("resource_disposition") == "cleanup_pending":
                    managed = settlements._lock_original_managed_target(cur, ticket)
                    settlements._lock_origin(conn, cur, ticket, managed=managed)
                    settlements.confirm_disposition_resources(ticket, domain=domain, conn=conn)
                return 0, True
            managed = settlements._lock_original_managed_target(cur, ticket)
            settlements._lock_origin(conn, cur, ticket, managed=managed)
            cur.execute(f"SELECT * FROM {_common._table('operation_tasks')} WHERE id=%s FOR UPDATE",
                        (int(ticket["task_id"]),))
            task = cur.fetchone()
            cur.execute(f"""SELECT *, (heartbeat_at IS NULL OR
                heartbeat_at < now()-(%s * interval '1 second')) AS heartbeat_stale
                FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE""",
                (stale_seconds, int(ticket["run_id"])))
            run = cur.fetchone()
            if (not task or not run or int(run["task_id"]) != int(ticket["task_id"])
                    or str(run.get("run_uuid")) != str(ticket["run_uuid"])
                    or str(run.get("execution_id") or "") != str(ticket["execution_id"])
                    or run.get("source_system") in {"registration_jobs", "account_action_tasks"}):
                return 0, False
            terminal = str(run.get("status")) in _common._TERMINAL_STATUSES
            if not terminal and (str(run.get("status")) not in {"running", "cancelling", "settling"}
                                 or not run.get("heartbeat_stale")):
                return 0, False
            cur.execute(f"""SELECT lease_token,expires_at > now() AS valid
                FROM {_common._table('account_operation_leases')} WHERE run_id=%s FOR UPDATE""",
                (int(ticket["run_id"]),))
            leases = list(cur.fetchall())
            if any(lease["valid"] for lease in leases) or not _original_process_exited(ticket["owner"]):
                return 0, False
            if _exact_receipt(cur, ticket) or settlements.read_disposition(ticket, domain=domain, conn=conn):
                return 0, True
            if terminal:
                return _recover_terminal_permit(cur, run=run, ticket=ticket, leases=leases)
            result = _recovery_result(run)
            status, summary = result["status"], result["result_summary"]
            category, code, message = _common._error_fields(
                result["error_message"], stage="complete", task_type=str(task.get("task_type") or ""),
                result_summary=summary, task_status=status)
            cur.execute(f"""UPDATE {_common._table('operation_runs')}
                SET status=%s,completed_at=now(),heartbeat_at=now(),progress_stage='complete',
                    error_message=%s,error_category=%s,error_code=%s,result_summary=%s::jsonb
                WHERE id=%s AND run_uuid=%s AND execution_id=%s RETURNING *""",
                (status, message, category, code, _common._json(summary), int(run["id"]),
                 str(ticket["run_uuid"]), str(ticket["execution_id"])))
            from core.operations.diagnostics.adapters.control import control_observation
            from core.storage.operations.diagnostics import write_terminal_diagnostic_cur

            recovered_run = cur.fetchone()
            if recovered_run is not None:
                write_terminal_diagnostic_cur(
                    cur, run=dict(recovered_run), observation=control_observation(interrupted=True), legacy={},
                )
            cur.execute(f"""UPDATE {_common._table('operation_tasks')}
                SET status=%s,current_stage=%s,completed_at=now(),updated_at=now(),
                    error_message=%s,error_category=%s,error_code=%s,
                    target_status=CASE WHEN %s='attention_required' THEN 'attention_required' ELSE target_status END,
                    next_actions=%s::jsonb WHERE id=%s AND last_run_id=%s""",
                (status, "complete" if status == "attention_required" else "interrupted",
                 message, category, code, status, _common._json([{"action": "retry", "label": "重新执行"}]),
                 int(task["id"]), int(run["id"])))
            current_task = bool(cur.rowcount)
            cur.execute(f"""UPDATE {_common._table('operation_resources')}
                SET state='reconciliation_required',
                    detail=detail || '{{"reason":"worker_restart"}}'::jsonb
                WHERE run_id=%s AND state='acquired'""", (int(run["id"]),))
            resources = settlements._resource_snapshot(cur, int(run["id"]))
            event_uuid = uuid.uuid4().hex
            cur.execute(f"""INSERT INTO {_common._table('operation_events')}
                (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
                VALUES (%s,%s,%s,%s,%s,'WARNING',%s,%s,%s,%s::jsonb)""",
                (event_uuid, int(task["id"]), int(run["id"]), str(task["source_system"]), event_uuid,
                 "complete" if status == "attention_required" else "interrupted", f"run.{status}", message,
                 _common._json({"reason": "worker_restart", "outcome": summary["outcome"],
                                "reconcile_required": status == "attention_required",
                                "original_intent_committed": False})))
            for lease in leases:
                cur.execute(f"""DELETE FROM {_common._table('account_operation_leases')}
                    WHERE run_id=%s AND lease_token=%s AND expires_at <= now()""",
                    (int(run["id"]), str(lease["lease_token"])))
            if current_task:
                if task.get("parent_task_id"):
                    _runtime._reconcile_parent_task_cur(cur, int(task["parent_task_id"]))
                # Keep the logical-child wakeup fenced to this Task's current Run.
                cur.execute(f"""UPDATE {_common._table('operation_task_dependencies')}
                    SET status='ready',child_status=%s,child_result=%s::jsonb,ready_at=now(),
                        next_attempt_at=NULL,last_error=NULL,updated_at=now()
                    WHERE status='waiting' AND child_source_system=%s AND child_source_id=%s
                    RETURNING *""",
                    (status, _common._json(summary), str(task["source_system"]), str(task["id"])))
                ready_dependencies = [_common._row(dict(item)) or {} for item in cur.fetchall()]
                if task.get("task_type") == "codex_retry" and run.get("account_id"):
                    cur.execute(f"""UPDATE {postgres_store.qualified(record_store.ACCOUNTS.name)}
                        SET codex_execution_status='empty',codex_active_run_id=NULL,
                            codex_last_run_status=%s,
                            codex_status=CASE WHEN codex_status='success' THEN codex_status ELSE %s END,
                            updated_at=%s
                        WHERE id=%s AND codex_active_run_id=%s""",
                        (status, status, datetime.now().isoformat(timespec="seconds"),
                         int(run["account_id"]), int(run["id"])))
            _projection._refresh_batches(cur, [run.get("batch_id")])
            if managed:
                from core.storage.operations import bulk
                bulk.record_managed_change(conn, int(managed["id"]), event_kind="recovered")
            settlements.write_disposition(cur, ticket=ticket, result={
                "status": status, "result_summary": summary, "event_uuid": event_uuid,
                "original_intent_committed": False, "recovery_reason": "worker_exit_confirmed",
                "resource_disposition": _recovery_resource_disposition(resources),
                "resources": resources,
            })
    if ready_dependencies:
        from core.operations import task_gateway
        for dependency in ready_dependencies:
            task_gateway.notify_dependency_ready(dependency)
    return 1, True
