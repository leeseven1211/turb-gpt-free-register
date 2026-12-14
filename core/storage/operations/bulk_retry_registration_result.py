"""注册补密码关联的集合收口；不改写注册认证事实或远端结果。"""

from __future__ import annotations


import uuid

from core.accounts.password_evidence import password_is_confirmed
from core.operations.diagnostics.adapters.registration import completion_observation
from core.storage.operations import common



def _result(parent: dict, child: dict, account: dict | None) -> dict:
    handoff = dict(common._decode(parent.get("data"))["completion_handoff"])
    remaining = str(handoff.get("remaining_error") or "")
    waiting = child["status"] in common._ACTIVE_RUN_STATUSES
    complete = child["status"] == "success" and password_is_confirmed(account)
    error = remaining
    if waiting:
        status, message = "waiting", "注册认证已成功，正在自动补密码"
    elif complete:
        status = "partial_success" if remaining else "success"
        message = "自动补密码已完成，其他注册后处理仍待补齐" if remaining else "注册续跑和自动补密码均已完成"
    else:
        status, message = "partial_success", "自动补密码未完成，账号 Token 已保留"
        error = "; ".join(
            value
            for value in (
                remaining,
                child.get("error_message") or "registration_completion_incomplete: 自动补密码未完成",
            )
            if value
        )
    category, code, safe_error = common._error_fields(
        error or None, task_type="registration_resume", task_status=status
    )
    if not waiting and not complete and child.get("error_code"):
        category, code = child.get("error_category"), child["error_code"]
    summary = dict(common._decode(parent.get("result_summary")) or {})
    summary["completion_handoff"] = {
        **handoff,
        "run_id": int(child["run_id"]),
        "status": str(child["status"]),
        "message": message,
    }
    summary["child_tasks"] = [
        {
            "task_id": int(child["id"]),
            "run_id": int(child["run_id"]),
            "task_type": child["task_type"],
            "status": child["status"],
            "error_code": child.get("error_code"),
            "error_message": common._text(child.get("error_message") or "", 500),
        }
    ]
    actions = (
        [{"action": "await_child", "label": "等待自动补密码"}]
        if waiting
        else []
        if status == "success"
        else [{"action": "retry", "label": "重试未完成步骤"}]
    )
    event_uuid = uuid.uuid5(
        uuid.NAMESPACE_URL, f"registration-completion:{parent['id']}:{child['run_id']}:{status}"
    ).hex
    original_child = (
        child
        if (
            str(handoff.get("task_id")) == str(child["id"])
            and str(handoff.get("run_id")) == str(child["run_id"])
        )
        else None
    )
    return {
        "run_id": int(parent["id"]),
        "task_id": int(parent["task_id"]),
        "status": status,
        "stage": "waiting" if waiting else "complete",
        "waiting": waiting,
        "child_completed_at": child["completed_at"].isoformat() if child.get("completed_at") else None,
        "error_category": category,
        "error_code": code,
        "error_message": safe_error,
        "summary": common._scrub(summary),
        "actions": actions,
        "diagnostic": completion_observation(original_child, status=status, completed=complete),
        "emit_event": str(parent["status"]) != status or parent.get("error_message") != safe_error,
        "event_uuid": event_uuid,
        "message": message,
        "level": "INFO" if waiting or status == "success" else "WARNING",
        "detail": {"child_task_id": int(child["id"]), "child_status": str(child["status"])},
    }
