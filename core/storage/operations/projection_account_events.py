"""旧账号任务事件的兼容投影和步骤回写。"""
from __future__ import annotations

from core.operations.stages import normalize_stage, normalize_step_state
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.operations.projection_event_writer import write_events
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run


def _account_event_values(event: dict, operation_task_id: int, run_id: int | None) -> dict:
    level = str(event.get("level") or "INFO").upper()
    raw_stage = str(event.get("stage") or "event")
    stage = normalize_stage(raw_stage)
    detail = dict(event.get("detail")) if isinstance(event.get("detail"), dict) else {}
    detail.setdefault("raw_stage", raw_stage)
    explicit_state = normalize_step_state(detail.get("step_state"))
    stored_event_type = str(event.get("event_type") or "").strip()
    if explicit_state is not None:
        event_type = f"stage.{explicit_state}"
    elif stored_event_type:
        event_type = stored_event_type[:120]
    elif level == "ERROR":
        event_type = "stage.failed"
    else:
        message = str(event.get("message") or "")
        if raw_stage in {"queued", "running"}:
            event_type = "run.queued" if raw_stage == "queued" else "run.running"
        elif any(marker in message for marker in ("跳过", "无需", "暂时无法")):
            event_type = "stage.skipped"
        elif raw_stage.endswith("_result"):
            event_type = (
                "stage.failed"
                if level == "WARNING" or any(marker in message for marker in ("失败", "异常", "未完成"))
                else "stage.success"
            )
        elif raw_stage == "complete":
            event_type = "stage.success"
        elif any(marker in message for marker in ("已分配", "已启用", "已完成", "已写回", "已保存")):
            event_type = "stage.success"
        else:
            event_type = "note.info"
    category, code, _ = _common._error_fields(
        event.get("message") if level == "ERROR" else None, stage=stage,
    )
    source_id = str(event["id"])
    return {
        'event_uuid': _common._uuid('event', f'account_action_events:{source_id}'),
        'task_id': operation_task_id, 'run_id': run_id,
        'source_system': 'account_action_events', 'source_id': source_id,
        'created_at': _common._legacy_account_timestamp(event.get('created_at')) or _common._now(),
        'level': level, 'stage': stage, 'event_type': event_type, 'error_category': category,
        'error_code': code, 'message': _common._text(event.get('message'), 1600),
        'detail': _common._decode(_common._json(detail)),
    }


def _upsert_account_event(cur, event: dict, task_map: dict[int, int]) -> None:
    """保留旧门面的单条兼容入口。"""
    _upsert_account_events(cur, [event], task_map)


def _upsert_account_events(cur, events: list[dict], task_map: dict[int, int]) -> None:
    """事件按来源顺序归并；旧事件更正时仍以后续步骤终态为准。"""
    source_tasks = sorted({str(row["task_id"]) for row in events if int(row["task_id"]) in task_map})
    runs = {}
    for offset in range(0, len(source_tasks), 1000):
        rows = orm.rows(
            cur, Run, Run.source_system == "account_action_tasks",
            Run.source_id.in_(source_tasks[offset:offset + 1000]), fields=[Run.source_id, Run.id],
        )
        runs.update((int(row["source_id"]), row["id"]) for row in rows)

    steps, running = {}, {}
    for offset in range(0, len(events), 1000):
        values = []
        for event in events[offset:offset + 1000]:
            task_id = int(event["task_id"])
            if not task_map.get(task_id):
                continue
            run_id = runs.get(task_id)
            value = _account_event_values(event, task_map[task_id], run_id)
            values.append(value)
            event_type = value["event_type"]
            if run_id and event_type.startswith("stage."):
                state = normalize_step_state(event_type.removeprefix("stage."))
                if state is not None:
                    steps.setdefault(task_id, {})[value["stage"]] = state
                    if state == "running":
                        running[task_id] = value["stage"]
        write_events(cur, values)

    # 旧任务 upsert 会重设阶段，按旧顺序保留最后一次 running 指向的步骤。
    for task_id, progress in steps.items():
        updates = {"progress_steps": Run.progress_steps.op("||")(progress)}
        if task_id in running:
            updates["progress_stage"] = running[task_id]
            orm.change(cur, Task, {"current_stage": running[task_id]}, Task.id == task_map[task_id])
        orm.change(cur, Run, updates, Run.id == runs[task_id])
