"""任务中心批量动作的分组受理、取消与逐项响应。"""
from __future__ import annotations

import hashlib
import logging
import uuid
from collections import defaultdict

from core.storage.operations import store as operation_task_store
from core.accounts.operation_coordinator import RUNTIME_SOURCE_SYSTEM
from core.operations import task_gateway
from core.operations.control_policy import TERMINATION_UNAVAILABLE_MESSAGE, supports_task_center_termination


def _accept_bulk_operation_action(
    action: str,
    task_ids: list[int],
    *,
    request_key: str | None = None,
    operation_logger: logging.Logger | None = None,
    observed_tasks: dict[int, dict] | None = None,
    on_item=None,
) -> dict:
    """按集合读取和归组，精确受理选中的任务。"""
    from core.operations import action_service

    if action == "delete":
        result = operation_task_store.delete_tasks_many(task_ids)
        accepted = [
            {"task_id": task_id, "state": "deleted", "message": "任务已从任务中心隐藏"}
            for task_id in result.get("deleted", [])
        ]
        return {
            "ok": True,
            "action": action,
            "accepted": accepted,
            "accepted_count": len(accepted),
            **result,
        }

    observed = (
        operation_task_store.get_action_tasks_many(task_ids)
        if observed_tasks is None else observed_tasks
    )
    tasks = {task_id: observed[task_id] for task_id in task_ids if task_id in observed}
    managed_task_ids = {task_id for task_id, task in tasks.items() if task.get("_managed_target_round_id")}
    if action == "retry":
        from core.operations.task_center_retry_wave import accept_retries
        native_retries = accept_retries(tasks, excluded=managed_task_ids,
            request_key=request_key, operation_logger=operation_logger)
        from core.operations.task_center_sentinel import accept_retries as accept_sentinel_retries
        sentinel_retries = (
            accept_sentinel_retries(tasks) if not request_key or len(request_key) <= 128 else {}
        )
        managed_retries = action_service._accept_managed_retries(tasks, request_key=request_key)
    else:
        managed_retries = {}
        native_retries = {}
        sentinel_retries = {}
    cancelled = action_service._accept_pending_cancellations(tasks) if action == "cancel" else {}
    if action == "cancel":
        from core.operations.task_center_cancel import accept_cancellations
        special_cancellations = accept_cancellations(tasks)
    else:
        special_cancellations = {}
    accepted: list[dict] = []
    skipped: list[dict] = []
    for task_id in task_ids:
        task = tasks.get(task_id)
        if not task:
            item = {"task_id": task_id, "error": "任务不存在"}
            skipped.append(item)
            if on_item is not None:
                on_item(task_id, None, item)
            continue
        task_status = str(task.get("status") or "").strip().lower()
        if action == "cancel" and task_status != "queued":
            skipped.append({"task_id": task_id, "error": "只有排队中的任务可以取消"})
            continue
        if action == "terminate" and (
            not supports_task_center_termination(task)
            or task_status not in action_service.active_operation_statuses
            or task_status == "queued"
        ):
            skipped.append({"task_id": task_id, "error": TERMINATION_UNAVAILABLE_MESSAGE})
            continue
        if task_id in managed_retries:
            payload, status = managed_retries[task_id]
        elif task_id in native_retries:
            payload, status = native_retries[task_id]
        elif task_id in sentinel_retries:
            payload, status = sentinel_retries[task_id]
        elif task_id in cancelled:
            error = cancelled[task_id]
            payload, status = (
                ({"ok": False, "error": error}, 409) if error else
                ({"ok": True, "state": "cancelled", "message": "已记录停止请求，任务将在安全检查点收口"}, 200)
            )
        elif task_id in special_cancellations:
            payload, status = special_cancellations[task_id]
        elif action == "retry" and request_key and len(request_key) > 128:
            payload, status = {"ok": False, "error": "Idempotency-Key 不能超过 128 字符"}, 422
        else:
            retry_options = {}
            if action == "retry" and action_service._is_team_operation(task) and request_key is not None:
                from core.teams.errors import TeamError
                from core.teams.validation import idempotency_key
                try:
                    validated_key = idempotency_key(request_key, {})
                except TeamError as exc:
                    skipped.append({"task_id": task_id, "error": exc.message})
                    continue
                # 集合 HTTP 请求内每个固定任务有独立且可重放的请求键。
                retry_options["request_key"] = "team-operation-retry:" + hashlib.sha256(
                    f"{validated_key}:{task_id}".encode(),
                ).hexdigest()
            payload, status = action_service._dispatch_operation_action(
                task_id, task, action, expected_status=task_status,
                operation_logger=operation_logger, managed_retry_checked=True,
                **retry_options,
            )
        if 200 <= status < 300 and payload.get("ok", payload.get("accepted", False)) and payload.get("state") != "empty":
            item = {
                "task_id": task_id,
                "state": payload.get("state") or payload.get("status") or "accepted",
                "message": payload.get("message") or "",
            }
            accepted.append(item)
            if on_item is not None:
                on_item(task_id, item, None)
        else:
            item = {
                "task_id": task_id,
                "error": payload.get("error") or payload.get("message") or "操作未接受",
            }
            skipped.append(item)
            if on_item is not None:
                on_item(task_id, None, item)
    return {
        "ok": True,
        "action": action,
        "accepted": accepted,
        "accepted_count": len(accepted),
        "skipped": skipped,
        "skipped_count": len(skipped),
    }


def _accept_pending_cancellations(tasks: dict[int, dict]) -> dict[int, str | None]:
    from core.operations import action_service
    from core.storage.operations import bulk_facts

    selected: dict[int, int] = {}
    reasons: dict[int, str] = {}
    for task_id, task in tasks.items():
        if task.get("status") != "queued" or task.get("_managed_target_round_id"):
            continue
        handler = task_gateway.operation_action(
            task.get("task_type") or "", "cancel", source_system=task.get("source_system"),
        )
        if handler is task_gateway.default_operation_cancel:
            reason = "用户手动停止统一 durable operation"
        elif handler is action_service.cancel_runtime_task and task.get("source_system") == RUNTIME_SOURCE_SYSTEM:
            reason = "用户手动停止 WebUI durable operation"
        else:
            continue
        run = next((
            run for run in reversed(task.get("runs") or [])
            if run.get("status") == "queued"
        ), None)
        if run and run.get("id") and not (run.get("data") or {}).get("bulk_target_round_id"):
            run_id = int(run["id"])
            selected[task_id] = run_id
            reasons[run_id] = reason
    if not selected:
        return {}
    try:
        replies = bulk_facts.request_cancel_runs_many(reasons)
    except Exception:
        action_service.action_logger.exception("批量取消普通排队任务失败")
        return dict.fromkeys(selected, "停止入口异常，请刷新后重试")
    if any(reason is None for reason in replies.values()):
        task_gateway.notify_dispatch()
    return {task_id: replies[run_id] for task_id, run_id in selected.items()}


def _accept_managed_retries(
    tasks: dict[int, dict], *, request_key: str | None,
) -> dict[int, tuple[dict, int]]:
    from core.bulk_operations import service
    from core.operations import action_service

    identities = {task_id: task.get("_managed_target_round_id") for task_id, task in tasks.items()}
    managed = {task_id: identity for task_id, identity in identities.items() if identity}
    if not managed or (request_key and len(request_key) > 128):
        return {}
    try:
        targets = operation_task_store.get_managed_retry_targets(sorted({int(value) for value in managed.values()}))
    except Exception:
        action_service.action_logger.exception("任务中心受管批量重试归属读取失败")
        return {task_id: ({"ok": False, "unavailable": True,
            "error_code": "managed_retry_unavailable", "error": "批量任务重跑暂不可用，请刷新后重试"}, 503)
            for task_id in managed}
    replies = {}
    groups: dict[int, dict[int, int]] = defaultdict(dict)
    for task_id, target_round_id in managed.items():
        target = targets.get(int(target_round_id))
        if not target:
            replies[task_id] = ({"ok": False, "error": "批量任务归属缺失，已保留原任务，请检查数据。"}, 409)
            continue
        groups[int(target["batch_id"])][task_id] = int(target["canonical_target_id"])

    for batch_id, members in groups.items():
        scope = {"kind": "targets", "target_ids": [str(value) for value in sorted(set(members.values()))]}
        try:
            result = service.create_round(
                batch_id, {"source": {"view": "current"}, "selection": scope},
                f"operations-bulk-retry:{request_key}" if request_key else f"manual-task-retry:{uuid.uuid4().hex}",
            )
            reply = {"ok": True, "accepted": True, "state": result["state"]}, 202
        except ValueError as exc:
            reply = {"ok": False, "error": str(exc)}, getattr(exc, "status", 409)
        except Exception:
            action_service.action_logger.exception("任务中心受管批量重试轮次创建失败：batch_id=%s", batch_id)
            reply = {"ok": False, "unavailable": True, "error_code": "managed_retry_unavailable",
                "error": "批量任务重跑暂不可用，请刷新后重试"}, 503
        replies.update(dict.fromkeys(members, reply))
    return replies
