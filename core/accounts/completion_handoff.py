"""账号补全父子任务交接和持久依赖的投递。"""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import Any


def apply_settlement_dependency(entry, payload: Mapping[str, Any], *, deadline=None) -> bool:
    """父任务结算后投递已有的子任务依赖，沿用调用方绑定的数据库域。"""
    del deadline
    parent_id = int(payload["parent_source_id"])
    parent_run_id = int(payload["parent_run_id"])
    parent = entry.operation_task_store.get_task(parent_id, include_events=False) or {}
    if int(parent.get("last_run_id") or 0) != parent_run_id:
        # 较新的 Run 已取代本次续接。
        return True
    if str(parent.get("status") or "").lower() not in {
        "partial_success", "success", "failed", "attention_required", "cancelled",
        "deactivated", "unsupported",
    }:
        return False
    dependency = entry.operation_task_store.register_task_dependency(
        parent_source_system=str(payload["parent_source_system"]),
        parent_source_id=str(parent_id),
        child_source_system=str(payload["child_source_system"]),
        child_source_id=str(payload["child_source_id"]),
        dependency_type=str(payload["dependency_type"]),
        payload=deepcopy(dict(payload.get("payload") or {})),
        expected_parent_run_id=parent_run_id,
    )
    if dependency.get("dependency_stale"):
        return True
    if dependency.get("status") == "ready":
        entry.task_gateway.notify_dependency_ready(dependency)
    elif (
        dependency.get("status") == "waiting"
        and payload["child_source_system"] in {"native_operations", entry.RUNTIME_SOURCE_SYSTEM}
        and str(payload["child_source_id"]).isdigit()
    ):
        child = entry.operation_task_store.get_task(
            int(payload["child_source_id"]), include_events=False,
        ) or {}
        ready = entry.operation_task_store.mark_task_dependency_ready(
            child_source_system=str(payload["child_source_system"]),
            child_source_id=str(payload["child_source_id"]),
            child_status=str(child.get("status") or ""),
            child_result=child.get("result_summary") or {},
        )
        for item in ready:
            entry.task_gateway.notify_dependency_ready(item)
    return True

def save_handoff(state, *, child_source_system: str, child_source_id: object, payload: dict) -> None:
    context = state.context
    if context is not None:
        state.result_summary["completion_handoff"] = {
            "child_source_system": child_source_system,
            "child_source_id": str(child_source_id or ""),
            "remaining_steps": list(payload.get("remaining_steps") or []),
        }
        context.add_settlement_obligation(
            "completion_dependency",
            resource_identity=f"completion:{context.run_id}:{child_source_system}:{child_source_id}",
            payload={
                "parent_source_system": getattr(context, "source_system", state.entry.RUNTIME_SOURCE_SYSTEM),
                "parent_source_id": str(int(state.task_id)),
                "parent_run_id": context.run_id,
                "child_source_system": child_source_system,
                "child_source_id": str(child_source_id or ""),
                "dependency_type": "account_completion",
                "payload": deepcopy({**payload, "parent_run_id": context.run_id}),
            },
            blocks_permit=False,
        )


def register_child_dependency(
    state, *, child_source_system: str, child_source_id: object, payload: dict[str, Any],
) -> None:
    context = state.context
    entry = state.entry
    if not child_source_id:
        return
    if context is not None:
        # 原生续接通过该 Run 的结算义务投递，可在回执确认后进程中断时恢复。
        return
    try:
        dependency = entry.operation_task_store.register_task_dependency(
            parent_source_system="account_action_tasks",
            parent_source_id=str(int(state.task_id)),
            child_source_system=child_source_system,
            child_source_id=str(child_source_id),
            dependency_type="account_completion",
            payload={**payload},
        )
        if dependency.get("status") == "ready":
            entry.task_gateway.notify_dependency_ready(dependency)
        elif (
            dependency.get("status") == "waiting"
            and child_source_system in {"native_operations", entry.RUNTIME_SOURCE_SYSTEM}
            and str(child_source_id).isdigit()
        ):
            # 完成通知使用逻辑任务 ID；补读已结束的快速子任务，覆盖登记前完成的竞态。
            child = entry.operation_task_store.get_task(int(child_source_id), include_events=False) or {}
            ready = entry.operation_task_store.mark_task_dependency_ready(
                child_source_system=child_source_system,
                child_source_id=str(child_source_id),
                child_status=str(child.get("status") or ""),
                child_result=child.get("result_summary") or {},
            )
            for item in ready:
                entry.task_gateway.notify_dependency_ready(item)
    except (
        entry.task_gateway.OperationSettlementPending,
        entry.task_gateway.OperationSettlementConflict,
        entry.task_gateway.OperationSettlementFenced,
    ):
        raise
    except Exception:
        # 保留父任务的部分结果与已提交的子任务，后续对账补写依赖关系。
        entry.logger.exception(
            "补全父子依赖写入失败：parent_task_id=%s child=%s:%s",
            state.task_id, child_source_system, child_source_id,
        )
