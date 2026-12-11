"""Team 子任务的结果、阶段与轮询修订号投影。"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from core.operations.presentation import public_result_status
from core.operations.progress import build_progress_snapshot
from core.operations.stages import stage_label
from core.storage.operations import common as _common


def _mapping(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}


def _placeholder(task_id: int | None, run_id: int | None, task_type: str) -> dict[str, Any]:
    item: dict[str, Any] = {
        "task_id": task_id,
        "run_id": run_id,
        "task_type": task_type,
        "available": False,
    }
    return item


def _child_view(
    task: Mapping[str, Any],
    run: dict[str, Any],
    events: list[dict[str, Any]],
    *,
    public_status: bool,
) -> dict[str, Any]:
    task_id = int(task["id"])
    run_id = int(run["id"])
    task_type = str(task.get("task_type") or "")
    snapshot = build_progress_snapshot(task_id, run_id, task_type, run, events)
    failure = snapshot.get("failure") if isinstance(snapshot.get("failure"), Mapping) else {}
    internal_status = str(run.get("status") or "")
    status = public_result_status(internal_status, run.get("result_summary")) if public_status else internal_status
    summary = _mapping(run.get("result_summary"))
    data = _mapping(run.get("data"))
    observed_current = _mapping(snapshot.get("current"))
    current_stage = (
        failure.get("stage")
        or summary.get("failure_stage")
        or summary.get("stage")
        or data.get("failure_stage")
        or data.get("stage")
        or observed_current.get("raw_stage")
        or observed_current.get("step_id")
        or run.get("progress_stage")
    )
    if (
        str(run.get("status") or "").lower() in {"queued", "waiting", "stopping", "cancelling", "settling"}
        and data.get("last_requeue_reason")
        and not (
            failure.get("stage")
            or summary.get("failure_stage")
            or summary.get("stage")
            or data.get("failure_stage")
            or observed_current
        )
    ):
        current_stage = "queued"
    error_info = failure.get("error_info")
    error_message = failure.get("message") or _common._text(run.get("error_message")) or None
    return {
        "task_id": task_id,
        "run_id": run_id,
        "task_type": task_type,
        "status": status,
        "current_stage": current_stage,
        "current_stage_label": stage_label(current_stage) if current_stage else None,
        # 只采用数据库的真实值；没有持久化时长时保持 None。
        "duration_ms": run.get("duration_ms"),
        "started_at": run.get("started_at"),
        "completed_at": run.get("completed_at"),
        "error_message": error_message,
        "error_info": error_info,
        "available": True,
    }


def attach_child_tasks(progress: dict[str, Any], child_tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """写入固定子任务结果并让轮询修订号覆盖子状态变化。"""
    outcome = progress.setdefault("outcome", {})
    outcome["child_tasks"] = child_tasks
    progress["revision"] = hashlib.sha256(
        json.dumps(progress, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()[:16]
    return progress
