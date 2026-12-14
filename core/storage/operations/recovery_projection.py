"""中断 Run 的任务、依赖、资源及 Codex 账号投影。"""
from __future__ import annotations

import uuid
from datetime import datetime

from core.storage.orm.array_predicates import array_member
from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import common as _common
from core.storage.operations import runtime as _runtime
from sqlalchemy import case, func, insert, select, update
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event
from core.storage.orm.operation_runtime_entities import OperationResource as Resource, OperationDependency as Dependency
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import row_session
from core.storage.orm.operation_commands import change, columns, rows, operation_session


def project_orphaned_tasks_cur(cur, recovered: list[dict], run_ids: list[int]) -> tuple[list[int], list[dict]]:
    ready_dependencies: list[dict] = []
    task_ids = [int(row["task_id"]) for row in recovered]
    current_task_ids: list[int] = []
    source_by_task: dict[int, str] = {}
    status_by_task: dict[int, str] = {
        int(row["task_id"]): str(row.get("status") or "interrupted")
        for row in recovered
    }
    if task_ids:
        source_by_task = {int(row["id"]): str(row.get("source_system") or "native_operations")
                          for row in rows(cur.connection, select(Task.id, Task.source_system).where(array_member(Task.id, task_ids)))}
        for row in recovered:
            recovered_status = status_by_task[int(row["task_id"])]
            category, code, error_message = _common._error_fields(
                row.get("error_message"), stage="complete", task_type=str(row.get("task_type") or ""),
                result_summary=_common._decode(row.get("result_summary")), task_status=recovered_status,
            )
            change(cur.connection, Run, {"error_category": category, "error_code": code}, Run.id == int(row["id"]))
            changed = change(cur.connection, Task, {
                "status": recovered_status,
                "current_stage": "complete" if recovered_status == "attention_required" else "interrupted",
                "completed_at": func.now(), "updated_at": func.now(),
                "error_message": error_message, "error_category": category, "error_code": code,
                "target_status": "attention_required" if recovered_status == "attention_required" else Task.target_status,
                "next_actions": [{"action": "retry", "label": "重新执行"}],
            }, Task.id == int(row["task_id"]), Task.last_run_id == int(row["id"]))
            if changed:
                current_task_ids.append(int(row["task_id"]))
        from core.operations.diagnostics.adapters.control import control_observation
        from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

        write_terminal_run_diagnostics_cur(
            cur, observations={int(row["id"]): control_observation(interrupted=True) for row in recovered},
            source_systems=tuple(sorted({str(row["source_system"]) for row in recovered})),
            include_legacy=False,
        )
        change(cur.connection, Resource, {"state": "reconciliation_required",
            "detail": Resource.detail.op("||")({"reason": "worker_restart"}),
        }, array_member(Resource.run_id, run_ids), Resource.state == "acquired")
        for row in recovered:
            recovered_status = status_by_task[int(row["task_id"])]
            event_uuid = uuid.uuid4().hex
            with operation_session(cur.connection) as session:
                session.execute(insert(Event).values(
                    event_uuid=event_uuid, task_id=int(row["task_id"]), run_id=int(row["id"]),
                    source_system=source_by_task.get(int(row["task_id"]), "native_operations"), source_id=event_uuid,
                    level="WARNING", stage="complete" if recovered_status == "attention_required" else "interrupted",
                    event_type="run.attention_required" if recovered_status == "attention_required" else "run.interrupted",
                    message=str(row.get("error_message") or "执行进程已中断，当前步骤未完成"),
                    detail=_common._decode(_common._json({"reason": "worker_restart",
                        "outcome": "request_unknown" if recovered_status == "attention_required" else "interrupted",
                        "reconcile_required": recovered_status == "attention_required"})),
                ))
        if current_task_ids:
            parents = rows(cur.connection, select(Task.parent_task_id).where(
                array_member(Task.id, current_task_ids), Task.parent_task_id.is_not(None),
            ).distinct())
            for parent in parents:
                _runtime._reconcile_parent_task_cur(cur, int(parent["parent_task_id"]))
            from core.storage.operations import registration_completion

            for row in recovered:
                if str(row.get("task_type") or "") == "password_setup" and int(row["task_id"]) in current_task_ids:
                    registration_completion.reconcile_for_child(cur, int(row["task_id"]))
            # A dependency is keyed to the logical child task, but an old
            # attempt must not wake it after a newer retry has become the
            # task's last_run_id. Only tasks whose current attempt was
            # actually interrupted are eligible here.
            for recovered_status in ("interrupted", "attention_required"):
                for source_system in sorted({source_by_task.get(task_id, "native_operations") for task_id in current_task_ids}):
                    source_task_ids = [
                        str(task_id) for task_id in current_task_ids
                        if status_by_task.get(task_id) == recovered_status
                        and source_by_task.get(task_id, "native_operations") == source_system
                    ]
                    if not source_task_ids:
                        continue
                    statement = update(Dependency).values(
                        status="ready", child_status=recovered_status,
                        child_result=_common._decode(_common._json({"status": recovered_status, "reason": "worker_restart",
                            "outcome": "request_unknown" if recovered_status == "attention_required" else "interrupted",
                            "reconcile_required": recovered_status == "attention_required"})),
                        ready_at=func.now(), next_attempt_at=None, last_error=None, updated_at=func.now(),
                    ).where(Dependency.status == "waiting", Dependency.child_source_system == source_system,
                            array_member(Dependency.child_source_id, source_task_ids)).returning(*columns(Dependency))
                    ready_dependencies.extend(_common._row(dependency) or {} for dependency in rows(cur.connection, statement))
    return task_ids, ready_dependencies


def project_orphaned_codex_accounts_cur(cur, recovered: list[dict]) -> None:
    # Only the Codex adapter owns these legacy account columns.  A stale
    # live/refresh/setup run must not clear Codex or other business state
    # merely because the generic durable recovery pass saw its account id.
    codex_status_by_account: dict[int, str] = {}
    for row in recovered:
        if row.get("account_id") and str(row.get("task_type") or "") == "codex_retry":
            account_number = int(row["account_id"])
            codex_status_by_account[account_number] = (
                "attention_required"
                if str(row.get("status") or "") == "attention_required"
                else "interrupted"
            )
    for account_number, last_status in codex_status_by_account.items():
        account = record_model(record_store.ACCOUNTS)
        with row_session(cur.connection) as session:
            session.execute(update(account).values(
                codex_execution_status="empty", codex_active_run_id=None, codex_last_run_status=last_status,
                codex_status=case((account.codex_status == "success", account.codex_status), else_=last_status),
                updated_at=datetime.now().isoformat(timespec="seconds"),
            ).where(account.id == account_number), execution_options={"synchronize_session": False})
