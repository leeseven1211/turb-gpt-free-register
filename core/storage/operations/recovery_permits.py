"""持许可执行的精确恢复与结算凭据。"""
from __future__ import annotations

import uuid
from collections.abc import Mapping
from datetime import datetime

from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import common as _common
from core.storage.operations import projection as _projection
from core.storage.operations import runtime as _runtime
from sqlalchemy import case, delete, func, insert, literal_column, or_, select, update
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease, OperationResource as Resource, OperationDependency as Dependency
from core.storage.orm.operation_commands import by_id, change, columns, first, operation_session, rows
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import row_session
from core.storage.orm.execution_entities import ExecutionPermit
from core.storage.orm.runtime_access import columns as permit_columns, first as permit_first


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

    event = first(cur.connection, select(Event.id, Event.event_uuid).where(
        Event.run_id == int(run["id"]), Event.task_id == int(run["task_id"]),
        Event.event_type == f"run.{run['status']}", Event.event_uuid != "",
    ).order_by(Event.id.desc()).limit(1))
    if not event:
        return 0, False
    resources = settlements._resource_snapshot(cur, int(run["id"]))
    for lease in leases:
        with operation_session(cur.connection) as session:
            session.execute(delete(Lease).where(Lease.run_id == int(run["id"]), Lease.lease_token == str(lease["lease_token"]),
                Lease.expires_at <= func.now()), execution_options={"synchronize_session": False})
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
            locked = permit_first(conn, select(*permit_columns(ExecutionPermit)).where(
                ExecutionPermit.permit_id == row["permit_id"], ExecutionPermit.execution_id == row["execution_id"],
                ExecutionPermit.released_at.is_(None),
            ).with_for_update(skip_locked=True), permit_schema=domain.permit_schema)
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
            task = by_id(conn, Task, int(ticket["task_id"]), lock=True)
            run = first(conn, select(*columns(Run), or_(Run.heartbeat_at.is_(None),
                Run.heartbeat_at < func.now() - stale_seconds * literal_column("interval '1 second'")).label("heartbeat_stale")
            ).where(Run.id == int(ticket["run_id"])).with_for_update())
            if (not task or not run or int(run["task_id"]) != int(ticket["task_id"])
                    or str(run.get("run_uuid")) != str(ticket["run_uuid"])
                    or str(run.get("execution_id") or "") != str(ticket["execution_id"])
                    or run.get("source_system") in {"registration_jobs", "account_action_tasks"}):
                return 0, False
            terminal = str(run.get("status")) in _common._TERMINAL_STATUSES
            if not terminal and (str(run.get("status")) not in {"running", "cancelling", "settling"}
                                 or not run.get("heartbeat_stale")):
                return 0, False
            leases = rows(conn, select(Lease.lease_token, (Lease.expires_at > func.now()).label("valid")).where(
                Lease.run_id == int(ticket["run_id"]),
            ).with_for_update())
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
            recovered_run = first(conn, update(Run).values(
                status=status, completed_at=func.now(), heartbeat_at=func.now(), progress_stage="complete",
                error_message=message, error_category=category, error_code=code, result_summary=_common._decode(_common._json(summary)),
            ).where(Run.id == int(run["id"]), Run.run_uuid == str(ticket["run_uuid"]),
                    Run.execution_id == str(ticket["execution_id"])).returning(*columns(Run)))
            from core.operations.diagnostics.adapters.control import control_observation
            from core.storage.operations.diagnostics import write_terminal_diagnostic_cur

            if recovered_run is not None:
                write_terminal_diagnostic_cur(
                    cur, run=dict(recovered_run), observation=control_observation(interrupted=True), legacy={},
                )
            current_task = bool(change(conn, Task, {
                "status": status, "current_stage": "complete" if status == "attention_required" else "interrupted",
                "completed_at": func.now(), "updated_at": func.now(), "error_message": message,
                "error_category": category, "error_code": code,
                "target_status": "attention_required" if status == "attention_required" else Task.target_status,
                "next_actions": [{"action": "retry", "label": "重新执行"}],
            }, Task.id == int(task["id"]), Task.last_run_id == int(run["id"])))
            change(conn, Resource, {"state": "reconciliation_required",
                "detail": Resource.detail.op("||")({"reason": "worker_restart"}),
            }, Resource.run_id == int(run["id"]), Resource.state == "acquired")
            resources = settlements._resource_snapshot(cur, int(run["id"]))
            event_uuid = uuid.uuid4().hex
            with operation_session(conn) as session:
                session.execute(insert(Event).values(
                    event_uuid=event_uuid, task_id=int(task["id"]), run_id=int(run["id"]),
                    source_system=str(task["source_system"]), source_id=event_uuid, level="WARNING",
                    stage="complete" if status == "attention_required" else "interrupted", event_type=f"run.{status}", message=message,
                    detail=_common._decode(_common._json({"reason": "worker_restart", "outcome": summary["outcome"],
                        "reconcile_required": status == "attention_required", "original_intent_committed": False})),
                ))
                for lease in leases:
                    session.execute(delete(Lease).where(Lease.run_id == int(run["id"]),
                        Lease.lease_token == str(lease["lease_token"]), Lease.expires_at <= func.now()),
                        execution_options={"synchronize_session": False})
            if current_task:
                if task.get("parent_task_id"):
                    _runtime._reconcile_parent_task_cur(cur, int(task["parent_task_id"]))
                # Keep the logical-child wakeup fenced to this Task's current Run.
                ready_dependencies = [_common._row(item) or {} for item in rows(conn, update(Dependency).values(
                    status="ready", child_status=status, child_result=_common._decode(_common._json(summary)), ready_at=func.now(),
                    next_attempt_at=None, last_error=None, updated_at=func.now(),
                ).where(Dependency.status == "waiting", Dependency.child_source_system == str(task["source_system"]),
                        Dependency.child_source_id == str(task["id"])).returning(*columns(Dependency)))]
                if task.get("task_type") == "codex_retry" and run.get("account_id"):
                    account = record_model(record_store.ACCOUNTS)
                    with row_session(conn) as session:
                        session.execute(update(account).values(
                            codex_execution_status="empty", codex_active_run_id=None, codex_last_run_status=status,
                            codex_status=case((account.codex_status == "success", account.codex_status), else_=status),
                            updated_at=datetime.now().isoformat(timespec="seconds"),
                        ).where(account.id == int(run["account_id"]), account.codex_active_run_id == int(run["id"])),
                        execution_options={"synchronize_session": False})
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
