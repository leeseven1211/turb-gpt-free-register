"""任务事件到阶段事实的映射。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from core.operations import stages
from core.operations.progress_attempts import _record
from core.operations.progress_events import (
    _event_detail,
    _event_id,
    _event_state,
    _original_stage,
    _raw_stage,
)
from core.operations.progress_outcome import _child_dispatch_step, _child_tasks
from core.operations.progress_steps import (
    _add_unknown,
    _append_unique,
    _find_step,
    _progress_child_id,
    _raw_to_main,
    _step,
)
from core.operations.progress_terminal import _remote_boundary_step
from core.operations.stages import TASK_TEMPLATES, is_task_lifecycle_stage, normalize_stage, stage_label


@dataclass
class StageObservations:
    states: dict[str, list[dict[str, Any]]]
    attempts: list[dict[str, Any]]
    activity: list[dict[str, Any]]
    lifecycle: dict[str, dict[str, Any]]
    recorded_steps: set[str]
    explicit: bool
    unmapped_activity: bool
    remote_or_resource_observed: bool


def observe_stages(
    task_key: str, run_value: dict[str, Any], steps: list[dict[str, Any]],
    source_events: list[dict[str, Any]], step_resolutions: dict[tuple[str, str], str | None],
) -> StageObservations:
    """按事件顺序登记步骤、尝试和任务级收尾事实。"""
    by_id = {item["id"]: item for item in steps}
    observations: dict[str, list[dict[str, Any]]] = {}
    activity: list[dict[str, Any]] = []
    attempts: list[dict[str, Any]] = []
    task_lifecycle: dict[str, dict[str, Any]] = {}
    explicit = False
    order = 0
    recorded_steps: set[str] = set()
    for value in _child_tasks(run_value.get("result_summary") or {}):
        step_ref = value.get("step_id") or value.get("main_step_id") or (
            _child_dispatch_step(value.get("task_type"))
            if task_key == "account_completion" and (value.get("task_id") or value.get("run_id"))
            else None
        )
        if step_ref:
            recorded_steps.add(str(step_ref))
    unmapped_activity = False
    remote_or_resource_observed = False
    for event in source_events:
        if not isinstance(event, dict):
            continue
        state = _event_state(event)
        raw = _raw_stage(event)
        detail = _event_detail(event)
        if is_task_lifecycle_stage(task_key, raw):
            # 外层账号配置覆盖网络、登录、密码及 2FA，不能把它归入任一
            # 业务阶段；单独保留证据，也避免收尾失败遮住实际失败位置。
            if state is not None:
                lifecycle = task_lifecycle.setdefault(raw, _step({"id": raw, "label": stage_label(raw), "group": "system"}, planned=False))
                _record(lifecycle, event, state, raw=_original_stage(event) or raw, child_id=None, order=order)
                explicit = explicit or bool(_event_id(event))
            continue
        recorded_id = _raw_to_main(task_key, raw, detail, steps, step_resolutions)
        if recorded_id is None and state is not None:
            # 本次配置/计划未列出的可选分支若已有真实事件，仍按稳定业务 ID 保留。
            stable_id = stages.resolve_step(task_key, raw, detail)
            explicit_id = str(detail.get("main_step_id") or detail.get("step_id") or "")
            definitions = TASK_TEMPLATES.get(task_key, ())
            definition = next((value for value in definitions if value["id"] == (stable_id or explicit_id)), None)
            if definition is None:
                definition = next((value for value in definitions if raw in {normalize_stage(stage) for stage in value["raw_stages"]}), None)
            if definition:
                recorded_id = definition["id"]
                if not _find_step(steps, recorded_id):
                    steps.insert(max(0, len(steps) - 1), _step(definition))
        boundary_id = _remote_boundary_step(task_key, event, steps, attempts) if recorded_id is None else None
        if boundary_id:
            recorded_id = boundary_id
            boundary_step = _find_step(steps, boundary_id)
            _append_unique(boundary_step["event_ids"], _event_id(event))
            _append_unique(boundary_step["raw_stages"], _original_stage(event))
        elif state is None and recorded_id and str(detail.get("main_step_id") or "") == recorded_id:
            scoped_step = _find_step(steps, recorded_id)
            if scoped_step is not None:
                _append_unique(scoped_step["event_ids"], _event_id(event))
        if recorded_id and detail.get("evidence") not in {"not_executed", "unobserved"} and not (
            state is None and detail.get("cancelled") is True
        ):
            recorded_steps.add(recorded_id)
        elif recorded_id is None and detail.get("evidence") not in {"not_executed", "unobserved"}:
            if state is not None:
                # 仅未映射的显式阶段状态迁移视为动态分支活动，note/resource/remote 不阻断阻塞收敛。
                unmapped_activity = True
            elif str(event.get("event_type") or "").startswith(("resource.", "remote.")):
                remote_or_resource_observed = True
        if state is None:
            continue
        if detail.get("evidence") != "legacy" and (
            _event_id(event) or any(key in detail for key in ("step_id", "main_step_id", "child_step_id", "instance_id"))
        ):
            explicit = True
        main_id = recorded_id
        if main_id is None:
            item = _add_unknown(steps, _original_stage(event) or raw)
            main_id = item["id"]
        item = by_id.get(main_id) or _find_step(steps, main_id)
        if item is None:
            continue
        by_id[main_id] = item
        if "legacy_index" in event and item.get("evidence") == "explicit":
            # 旧 progress_steps 只补充缺失证据，不能覆盖 transition 事件事实。
            continue
        child_id = _progress_child_id(task_key, main_id, raw, _original_stage(event), detail)
        attempt = _record(item, event, state, raw=_original_stage(event) or raw, child_id=child_id, order=order)
        record = {**attempt, "main_step_id": main_id, "child_step_id": child_id, "label": item["label"], "sequence": order}
        # 废号写回确认只证明账号状态已保存，不能把运行中的任务标成成功。
        if main_id != "result" or raw != "account_status":
            observations.setdefault(main_id, []).append({"state": state, "event_id": _event_id(event), "raw_stage": _original_stage(event) or raw})
        attempts.append(record)
        activity.append(record)
        order += 1
    return StageObservations(
        observations, attempts, activity, task_lifecycle, recorded_steps, explicit,
        unmapped_activity, remote_or_resource_observed,
    )
