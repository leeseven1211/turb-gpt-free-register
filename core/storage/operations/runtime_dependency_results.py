"""将子任务回执写回原父任务。"""
from __future__ import annotations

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
            cur.execute(
                f"SELECT * FROM {_common._table('operation_tasks')} WHERE id=%s",
                (int(parent_id),),
            )
        else:
            cur.execute(
                f"""
                SELECT * FROM {_common._table('operation_tasks')}
                WHERE source_system=%s AND source_id=%s
                """,
                (parent_system, parent_id),
            )
        parent = cur.fetchone()
        if not parent:
            return None
        parent = dict(parent)
        parent_task_id = int(parent["id"])
        observed_run_id = int(parent.get("last_run_id") or 0)
        if expected_parent_run_id is not None and observed_run_id != int(expected_parent_run_id):
            return {**(_common._row(parent) or {}), "dependency_stale": True}
        with bulk_execution.fact_update(bulk_fact_work(conn), observed_run_id):
            # 与准入/终态写回保持 Run→Task 顺序；读取任务身份本身不先持任务行锁。
            cur.execute(
                f"SELECT * FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE",
                (observed_run_id,),
            )
            parent_run = cur.fetchone()
            cur.execute(f"SELECT * FROM {_common._table('operation_tasks')} WHERE id=%s FOR UPDATE", (parent_task_id,))
            locked_parent = cur.fetchone()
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
            cur.execute(
                f"""
                UPDATE {_common._table('operation_tasks')}
                SET status=%s, target_status=%s, current_stage='complete',
                    next_actions=%s::jsonb, completed_at=COALESCE(completed_at, now()),
                    updated_at=now(), error_message=%s
                WHERE id=%s
                """,
                (
                    desired, target_status, _common._json(next_actions),
                    _common._text(
                        "子任务已确认废号，父任务停止重跑"
                        if deactivated else "子任务远端结果待核验，父任务禁止自动重做"
                        if unknown else "子任务失败，父任务保留部分成功结果",
                        1400,
                    ),
                    parent_task_id,
                ),
            )
            if parent_run:
                cur.execute(
                    f"""
                    UPDATE {_common._table('operation_runs')}
                    SET status=%s, progress_stage='complete', completed_at=COALESCE(completed_at, now()),
                        heartbeat_at=now(), result_summary=%s::jsonb,
                        error_message=%s
                    WHERE id=%s
                    """,
                    (
                        desired, _common._json(parent_summary),
                        "子任务已确认废号，父任务停止重跑"
                        if deactivated else "子任务远端结果待核验，父任务禁止自动重做"
                        if unknown else "子任务失败，父任务保留部分成功结果",
                        int(parent_run["id"]),
                    ),
                )
                if dependency_id and parent.get("task_type") == "account_completion":
                    from core.storage.operations.completion_diagnostics import write_dependency_diagnostic_cur

                    write_dependency_diagnostic_cur(cur, dependency_id=dependency_id, parent=parent, parent_run=parent_run)
            event_uuid = uuid.uuid4().hex
            cur.execute(
                f"""
                INSERT INTO {_common._table('operation_events')} (
                    event_uuid, task_id, run_id, source_system, source_id,
                    level, stage, event_type, message, detail
                ) VALUES (%s,%s,%s,%s,%s,'WARNING','complete',%s,%s,%s::jsonb)
                """,
                (
                    event_uuid, parent_task_id,
                    int(parent_run["id"]) if parent_run else None,
                    parent_system, event_uuid,
                    "task.dependency_deactivated" if deactivated else "task.dependency_unknown" if unknown else "task.dependency_failed",
                    "子任务已确认废号，父任务停止重跑" if deactivated else "子任务结果待核验，父任务暂停续接" if unknown else "子任务失败，父任务保留部分成功结果",
                    _common._json({"child_status": child_status_value, "child_result": child_payload}),
                ),
            )
            return _common._row(parent) or {}
