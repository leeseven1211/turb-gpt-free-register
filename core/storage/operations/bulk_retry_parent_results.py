"""重试子任务后集合收口父任务；保留每次父执行的审计边界。"""

from __future__ import annotations


from core.operations import run_log
from core.storage.operations import common



def _mapping(value) -> dict:
    decoded = common._decode(value)
    return dict(decoded) if isinstance(decoded, dict) else {}


def _ordinary_state(children: list[dict]) -> dict:
    if any(str(child.get("status") or "") in common._ACTIVE_RUN_STATUSES for child in children):
        return {
            "status": "waiting",
            "stage": "waiting",
            "target_status": "pending",
            "actions": [{"action": "await_child", "label": "等待子任务完成"}],
            "event_type": "task.waiting_for_child",
            "message": "父任务等待子任务完成，未占用账号操作租约",
            "level": "INFO",
        }
    statuses = {str(child.get("status") or "") for child in children}
    if statuses and statuses <= {"success"}:
        status, target, actions, message, level = (
            "success",
            "completed",
            [],
            "所有子任务已完成，父任务自动收口",
            "INFO",
        )
    elif "deactivated" in statuses:
        status, target, actions, message, level = (
            "deactivated",
            "account_deactivated",
            [],
            "子任务已确认废号，父任务停止重跑",
            "WARNING",
        )
    elif "attention_required" in statuses or any(
        str(child.get("status") or "") == "failed"
        and str(child.get("task_type") or "") in {"token_refresh", "live_check"}
        and (summary := _mapping(child.get("result_summary"))).get("outcome") == "request_unknown"
        and summary.get("cause_code") in {"password_change_required", "password_page_error"}
        for child in children
    ):
        status, target, actions, message, level = (
            "attention_required",
            "attention_required",
            [{"action": "reconcile", "label": "确认远端结果后继续"}],
            "子任务需要确认，父任务保留待对账状态",
            "WARNING",
        )
    else:
        status, target, actions, message, level = (
            "partial_success",
            "attention_required",
            [{"action": "retry", "label": "重试失败子任务"}],
            "子任务已结束，父任务保留部分成功结果",
            "WARNING",
        )
    return {
        "status": status,
        "stage": "complete",
        "target_status": target,
        "actions": actions,
        "event_type": "task.children_reconciled",
        "message": message,
        "level": level,
    }


def _child_summary(children: list[dict]) -> dict:
    summaries = []
    for child in children:
        summary, data = _mapping(child.get("result_summary")), _mapping(child.get("data"))
        summaries.append(
            {
                "task_id": int(child["id"]),
                "run_id": child.get("last_run_id"),
                "task_type": child.get("task_type"),
                "status": child.get("status"),
                "failure_stage": summary.get("failure_stage") or data.get("failure_stage"),
                "failure_event_id": summary.get("failure_event_id") or data.get("failure_event_id"),
                "error_code": child.get("error_code") or summary.get("error_code") or data.get("error_code"),
                "error_message": run_log.redact_text(
                    child.get("error_message")
                    or summary.get("error_message")
                    or data.get("failure_message")
                    or "",
                    500,
                ),
            }
        )
    return {
        "children": {str(child["id"]): str(child.get("status") or "") for child in children},
        "child_tasks": summaries,
    }
