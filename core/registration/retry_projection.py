"""为任务中心关联原注册任务并补充可执行的重跑动作。"""

import logging

from core.registration.retry_reads import _retry_jobs_by_ids, get_retry_info_bulk


logger = logging.getLogger("core.registration_service")


def attach_registration_resume_retry_info(tasks: list[dict]) -> None:
    """原注册与续跑按钮统一使用执行入口的校验，兼容旧待确认记录。"""
    task_actions = {
        "registration": "registration_retry", "registration_resume": "registration_resume",
        "codex": "codex_retry", "twofa": "twofa_retry", "plan_check": "plan_check",
    }
    selected: list[tuple[dict, int]] = []
    for task in tasks:
        if task.get("task_type") not in {"registration", "registration_resume"} or task.get("source_system") != "registration_chains":
            continue
        if task.get("target_status") not in {
            "not_created", "email_verification_pending", "request_unknown",
            "attention_required", "manual_reconcile", "account_available",
        }:
            continue
        task["retryable"] = False
        if task.get("status") in {"queued", "running", "stopping", "cancelling", "settling", "waiting"}:
            task["next_actions"] = []
            task["retry_reason"] = "任务仍在执行"
            continue
        source_id = next((
            action.get("source_job_id") for action in task.get("next_actions") or []
            if isinstance(action, dict) and action.get("action") in task_actions.values()
        ), None)
        if not source_id:
            runs = task.get("runs") or []
            latest = runs[-1] if runs else {}
            source_id = latest.get("source_id") if latest.get("source_system") == "registration_jobs" else None
        if not source_id:
            source_id = task.get("latest_legacy_job_id") or (task.get("data") or {}).get("latest_legacy_job_id")
        if not source_id:
            source_id = str(task.get("source_id") or "").split(":", 1)[0]
        task["next_actions"] = []
        task["retry_reason"] = "注册任务来源缺失，不能核验续跑身份"
        if str(source_id).isdigit():
            selected.append((task, int(source_id)))
    if not selected:
        return
    try:
        jobs = _retry_jobs_by_ids(sorted({ident for _, ident in selected}))
        infos = get_retry_info_bulk(list(jobs.values()))
    except Exception:
        logger.exception("任务中心读取注册重试能力失败，暂不展示续跑按钮")
        return
    for task, ident in selected:
        info = infos.get(ident) or {}
        task["retry_reason"] = info.get("retry_reason") or task["retry_reason"]
        if info.get("retryable") and info.get("retry_action") in task_actions:
            task["retryable"] = True
            task["retry_reason"] = info.get("retry_reason") or "可以重跑未完成步骤"
            action = task_actions[info["retry_action"]]
            task["next_actions"] = [{"action": action, "label": info.get("retry_label") or "重跑", "source_job_id": ident}]
