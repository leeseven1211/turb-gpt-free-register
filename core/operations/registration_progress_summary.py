"""注册批次所用的短摘要和失败阶段。"""
from __future__ import annotations

from typing import Any

from core.operations import stages
from core.operations.progress_attempts import _unrecovered_failures
from core.operations.progress_steps import _progress_child_id, _progress_child_label
from core.operations.stages import (
    flow_for,
    is_task_lifecycle_stage,
    normalize_stage,
    normalize_step_state,
    stage_label,
)


def registration_progress_summary(task_type: str, status: str, run: dict[str, Any]) -> dict[str, Any]:
    """从当前线路保存的紧凑阶段状态归并卡片位置。"""
    if status not in {"pending", "running", "stopping", "failed", "partial_success", "stopped", "cancelled"}:
        return {}
    labels = {step["id"]: step["label"] for step in flow_for(task_type, run)}
    observations = []
    for sequence, item in enumerate(run.get("recorded_progress") or ()):
        state = normalize_step_state(item.get("state"))
        if not state or item.get("evidence") in {"unobserved", "not_executed"}:
            continue
        original_stage = item["stage"]
        stage = normalize_stage(original_stage)
        if is_task_lifecycle_stage(task_type, stage):
            continue
        step_id = stages.resolve_step(task_type, stage, item, run)
        if step_id == "result":
            continue
        observations.append({
            "main_step_id": step_id or f"unknown:{stage}",
            "raw_stage": stage,
            "child_step_id": _progress_child_id(task_type, step_id or "", stage, original_stage, item),
            "state": state,
            "evidence": item.get("evidence") or "explicit",
            "sequence": sequence,
        })
    if status in {"pending", "running", "stopping"}:
        if not observations:
            return {}
        current = observations[-1]
        step_id, stage, child_id = (current[key] for key in ("main_step_id", "raw_stage", "child_step_id"))
        label = _progress_child_label(child_id) if child_id else labels.get(step_id, stage_label(stage))
        return {"current": {"step_id": step_id, "raw_stage": stage, "label": label}}
    failures = _unrecovered_failures(observations)
    if failures:
        step_id, stage = (failures[-1][key] for key in ("main_step_id", "raw_stage"))
    elif status == "failed":
        result = run.get("result_summary")
        diagnostics = run.get("failure_diagnostics_summary")
        result = result if isinstance(result, dict) else {}
        diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
        stage = next((normalize_stage(value) for value in (
            run.get("failure_stage"), result.get("failure_stage"), diagnostics.get("failure_stage"),
            observations[-1]["raw_stage"] if observations else None, run.get("progress_stage"),
        ) if value and normalize_stage(value) not in {"complete", "result"}), None)
        if not stage:
            return {}
        step_id = stages.resolve_step(task_type, stage, run=run) or stage
    else:
        return {}
    return {"failure": {"step_id": step_id, "stage": stage, "label": labels.get(step_id, stage_label(stage))}}
