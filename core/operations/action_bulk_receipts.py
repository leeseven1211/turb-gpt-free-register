"""Team 批量重跑的请求键、固定目标与逐项持久回执。"""
from __future__ import annotations

import hashlib
import json
import logging

from core import operation_task_store


def _team_bulk_payload_hash(action: str, task_ids: list[int]) -> str:
    return hashlib.sha256(json.dumps({
        "action": action, "task_ids": sorted(set(task_ids)),
    }, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read_team_bulk_operation_request(action: str, task_ids: list[int], request_key: str | None):
    """先读取 Team 集合原回执，不能因任务状态变化丢失已经受理的响应。"""
    if request_key is None or len(request_key) > 128:
        return None
    from core.operations import action_service
    from core.storage.operations import bulk_mutations as commands
    from core.teams.errors import TeamError

    request_hash = hashlib.sha256(f"team-taskcenter-bulk:{request_key.strip()}".encode()).hexdigest()
    command = commands.find_command_by_request_key_hash(request_hash)
    if command and (
        command["operation"] != "task_center_team_retry"
        or command["payload_hash"] != action_service._team_bulk_payload_hash(action, task_ids)
    ):
        raise TeamError("idempotency_conflict", "该请求键已用于其他动作或任务集合。", status=409)
    return command


def accept_bulk_operation_action(
    action: str,
    task_ids: list[int],
    *,
    request_key: str | None = None,
    operation_logger: logging.Logger | None = None,
) -> dict:
    """Team 集合复用既有持久命令和逐项回执，其他任务保留原受理路径。"""
    from core.operations import action_service

    command = action_service.read_team_bulk_operation_request(action, task_ids, request_key)
    if command and command["result"] is not None:
        return command["result"]
    if action != "retry":
        return action_service._accept_bulk_operation_action(
            action, task_ids, request_key=request_key, operation_logger=operation_logger,
        )
    observed = operation_task_store.get_action_tasks_many(task_ids)
    if command is None and not any(action_service._is_team_operation(task) for task in observed.values()):
        return action_service._accept_bulk_operation_action(
            action, task_ids, request_key=request_key, operation_logger=operation_logger,
            observed_tasks=observed,
        )
    from core.storage.operations import bulk_mutations as commands
    from core.teams.errors import TeamError
    from core.teams.validation import idempotency_key

    request_key = idempotency_key(request_key, {})
    if command is None:
        commands.init()
        request_hash = hashlib.sha256(f"team-taskcenter-bulk:{request_key}".encode()).hexdigest()
        try:
            with operation_task_store._connect() as conn:
                command, _ = commands.create_command(
                    operation="task_center_team_retry", request_key_hash=request_hash,
                    payload_hash=action_service._team_bulk_payload_hash(action, task_ids),
                    input_targets=task_ids, targets=task_ids, parameters={"action": action},
                    chunk_size=1, duplicate_count=0, conn=conn,
                )
        except ValueError as exc:
            if str(exc) != "idempotency_key_conflict":
                raise
            raise TeamError("idempotency_conflict", "该请求键已用于其他动作或任务集合。", status=409) from exc
    if command["result"] is not None:
        return command["result"]
    command_id = int(command["id"])
    with commands.inline_task_retry_owner(command_id) as owned:
        if not owned:
            raise TeamError("team_store_unavailable", "该批量请求仍在受理，请使用原请求键重试。",
                            status=503, retryable=True)
        command = commands.get_command(command_id)
        if command["result"] is not None:
            return command["result"]
        fixed_ids = [int(value) for value in command["targets"]]
        ordinals = {task_id: index for index, task_id in enumerate(fixed_ids)}
        receipts = commands.inline_task_retry_items(command_id)
        pending_ids = [task_id for task_id in fixed_ids if task_id not in receipts]

        def persist_item(task_id, accepted, skipped):
            commands.save_inline_task_retry_item(command_id, ordinals[task_id], {
                "key": task_id, "status": "updated" if accepted is not None else "skipped",
                "accepted": accepted, "skipped": skipped,
            })

        if pending_ids:
            action_service._accept_bulk_operation_action(
                action, pending_ids, request_key=request_key, operation_logger=operation_logger,
                observed_tasks=observed, on_item=persist_item,
            )
        receipts = commands.inline_task_retry_items(command_id)
        accepted = [receipts[task_id]["accepted"] for task_id in fixed_ids if receipts[task_id]["accepted"] is not None]
        skipped = [receipts[task_id]["skipped"] for task_id in fixed_ids if receipts[task_id]["skipped"] is not None]
        return commands.finish_inline_task_retry(command_id, {
            "ok": True, "action": action, "accepted": accepted, "accepted_count": len(accepted),
            "skipped": skipped, "skipped_count": len(skipped),
        })
