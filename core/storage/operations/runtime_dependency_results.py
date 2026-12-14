"""将子任务回执写回原父任务。"""
from __future__ import annotations
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event

import uuid
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema


def apply_task_dependency_result(
    *,
    parent_source_system: str,
    parent_source_id: str,
    child_status: str,
    child_result: dict | None = None,
    expected_parent_run_id: int | None = None,
    dependency_id: int | None = None,
) -> dict | None:
    """Persist a dependency failure/unknown outcome on its parent task.

    Runtime coordinators use their numeric logical task id as the parent
    source id while the task itself remains in its source namespace.  Other
    adapters may use the normal ``source_system/source_id`` pair.
    """
    _schema.init_operation_schema()
    parent_system = _common._text(parent_source_system, 120)
    parent_id = _common._text(parent_source_id, 240)
    child_status_value = _common._status(child_status)
    child_payload = dict(child_result or {})
    deactivated = child_status_value == "deactivated" or any(
        str(child_payload.get(key) or "").strip().lower() == "deactivated"
        for key in ("status", "requested_status")
    )
    unknown = child_status_value in {"request_unknown", "attention_required"} or (
        str(child_payload.get("outcome") or "").lower() == "request_unknown"
    )
    desired = "deactivated" if deactivated else "attention_required" if unknown else "partial_success"
    target_status = "account_deactivated" if deactivated else "attention_required"
    next_actions = [] if deactivated else (
        [{"action": "reconcile", "label": "确认远端结果后继续"}]
        if unknown else [{"action": "retry", "label": "重试失败子任务"}]
    )
    with _common._connect() as conn, conn.cursor() as cur:
        if parent_system == "webui_runtime" and parent_id.isdigit():
            entity_row = entities.first(conn, select(*entities.columns(Task)).where(Task.id == int(parent_id)))
        else:
            entity_row = entities.first(conn, select(*entities.columns(Task)).where(
                Task.source_system == parent_system, Task.source_id == parent_id))
        parent = entity_row
        if not parent:
            return None
        parent = dict(parent)
        parent_task_id = int(parent["id"])
        observed_run_id = int(parent.get("last_run_id") or 0)
        if expected_parent_run_id is not None and observed_run_id != int(expected_parent_run_id):
            return {**(_common._row(parent) or {}), "dependency_stale": True}
        with bulk_execution.fact_update(bulk_fact_work(conn), observed_run_id):
            # 与准入/终态写回保持 Run→Task 顺序；读取任务身份本身不先持任务行锁。
            entity_row = entities.first(conn, select(*entities.columns(Run)).where(Run.id == observed_run_id).with_for_update())
            parent_run = entity_row
            entity_row = entities.first(conn, select(*entities.columns(Task)).where(Task.id == parent_task_id).with_for_update())
            locked_parent = entity_row
            if not locked_parent:
                return None
            if int(locked_parent.get("last_run_id") or 0) != observed_run_id:
                return {**(_common._row(dict(locked_parent)) or {}), "dependency_stale": True}
            parent_summary = _common._decode(parent_run.get("result_summary")) if parent_run else {}
            parent_summary = dict(parent_summary) if isinstance(parent_summary, dict) else {}
            parent_summary.update({
                "child_status": child_status_value,
                "child_result": _common._scrub(child_payload),
            })
            if deactivated:
                parent_summary.update({"status": "deactivated", "requested_status": "deactivated"})
            elif unknown:
                parent_summary.update({"outcome": "request_unknown", "reconcile_required": True})
            entities.change(conn, update(Task).where(Task.id == parent_task_id).values(status=desired,
                target_status=target_status, current_stage='complete', next_actions=entities.payload(next_actions),
                completed_at=func.coalesce(Task.completed_at, func.now()), updated_at=func.now(), error_message=_common._text(
                "子任务已确认废号，父任务停止重跑" if deactivated else "子任务远端结果待核验，父任务禁止自动重做"
                if unknown else "子任务失败，父任务保留部分成功结果", 1400)))
            if parent_run:
                entities.change(conn, update(Run).where(Run.id == int(parent_run["id"])).values(status=desired,
                    progress_stage='complete', completed_at=func.coalesce(Run.completed_at, func.now()), heartbeat_at=func.now(),
                    result_summary=entities.payload(parent_summary), error_message="子任务已确认废号，父任务停止重跑" if deactivated
                    else "子任务远端结果待核验，父任务禁止自动重做" if unknown else "子任务失败，父任务保留部分成功结果"))
                if dependency_id and parent.get("task_type") == "account_completion":
                    from core.storage.operations.completion_diagnostics import write_dependency_diagnostic_cur

                    write_dependency_diagnostic_cur(cur, dependency_id=dependency_id, parent=parent, parent_run=parent_run)
            event_uuid = uuid.uuid4().hex
            entities.change(conn, insert(Event).values(event_uuid=event_uuid, task_id=parent_task_id,
                run_id=int(parent_run["id"]) if parent_run else None, source_system=parent_system, source_id=event_uuid,
                level='WARNING', stage='complete', event_type="task.dependency_deactivated" if deactivated
                else "task.dependency_unknown" if unknown else "task.dependency_failed", message="子任务已确认废号，父任务停止重跑"
                if deactivated else "子任务结果待核验，父任务暂停续接" if unknown else "子任务失败，父任务保留部分成功结果",
                detail=entities.payload({"child_status": child_status_value, "child_result": child_payload})))
            return _common._row(parent) or {}
