"""注册任务的路线尝试、OTP 证据及进度收口。"""
from __future__ import annotations

import uuid
from datetime import datetime

from core.storage.registration.job_legacy_callbacks import _registration_now
from core.storage.registration.job_source_writes import mutate_job, transition_payload
from core.storage.registration.job_progress import _JOB_PROGRESS_KEYS


def begin_job_route_attempt(
    job_id: int,
    *,
    retry_kind: str,
    retry_reason: str | None = None,
) -> int:
    """Start another automatic route attempt without joining stage durations.

    A registration job can rebuild its browser/proxy and execute the same stages
    again.  Preserve the previous route as an immutable summary and clear the
    current-stage projection so the next route receives fresh timestamps.
    """
    with mutate_job(job_id) as mutation:
        row = mutation.row
        if row is None:
            raise LookupError("任务不存在")
        now = _registration_now()
        current_no = max(1, int(row.get("route_attempt_no") or 1))
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}
        history = row.get("route_attempts")
        if not isinstance(history, list):
            history = []
        started_values = [
            str(item.get("started_at"))
            for item in steps.values()
            if isinstance(item, dict) and item.get("started_at")
        ]
        fallback_started = row.get("started_at")
        if isinstance(fallback_started, datetime):
            fallback_started = fallback_started.isoformat()
        history.append({
            "route_attempt_no": current_no,
            "status": "retried",
            "started_at": min(started_values) if started_values else fallback_started,
            "completed_at": now,
            "retry_kind": str(retry_kind or "automatic_retry")[:80],
            "retry_reason": str(retry_reason or "")[:300] or None,
            "progress_steps": steps,
        })
        next_no = current_no + 1
        mutation.changes = {
            "route_attempt_no": next_no,
            "internal_retry_count": max(0, int(row.get("internal_retry_count") or 0)) + 1,
            "internal_retry_kind": str(retry_kind or "automatic_retry")[:80],
            "internal_retry_last_reason": str(retry_reason or "")[:300] or None,
            "route_attempts": history[-10:],
            "progress_steps": {},
            "progress_stage": None,
            "progress_updated_at": now,
        }
        return next_no


def record_job_otp_evidence(
    job_id: int,
    *,
    request_kind: str | None = None,
    ui_ack: str | None = None,
    detail: str | None = None,
    failure_code: str | None = None,
) -> None:
    """Append redacted OTP request/delivery evidence to one execution row."""
    with mutate_job(job_id) as mutation:
        row = mutation.row
        if row is None:
            return
        events = row.get("otp_evidence")
        if not isinstance(events, list):
            events = []
        event = {
            "recorded_at": _registration_now(),
            "request_kind": str(request_kind or "")[:40] or None,
            "ui_ack": str(ui_ack or "")[:40] or None,
            "detail": str(detail or "")[:240] or None,
        }
        events.append({key: value for key, value in event.items() if value is not None})
        changes = {
            "otp_evidence": events[-20:],
            "otp_request_count": sum(1 for item in events if item.get("request_kind") in {"initial", "resend", "resume_login"}),
        }
        if failure_code:
            changes["otp_failure_code"] = str(failure_code)[:80]
        mutation.changes = changes
        mutation.payload = {"metadata": True}


def finish_job_progress(
    job_id: int,
    *,
    success: bool,
    detail: str | None = None,
    failure_state: str = "failed",
    status: str | None = None,
    email: str | None = None,
    account_id: int | None = None,
    error: str | None = None,
) -> None:
    """保留具体失败节点。普通结果和进度同事务收口，旧调用可单独更新进度。"""
    if status is None:
        if any(value is not None for value in (email, account_id, error)):
            raise ValueError("提交注册结果需要任务终态")
    elif status not in {"success", "partial_success", "failed", "stopped"}:
        raise ValueError("注册进度只能与任务终态一同收口")
    with mutate_job(job_id) as mutation:
        row = mutation.row
        if row is None:
            return
        now = _registration_now()
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}
        previous_ids = {
            key: item.get("transition_id") for key, item in steps.items() if isinstance(item, dict)
        }
        current = str(row.get("progress_stage") or "email")
        if current not in _JOB_PROGRESS_KEYS and current not in steps:
            current = "email"

        overall_started_at = row.get("started_at") or row.get("created_at") or now
        work_stage_keys = tuple(key for key in dict.fromkeys((*_JOB_PROGRESS_KEYS, *steps)) if key != "complete")

        if success:
            for key in work_stage_keys:
                item = steps.get(key)
                if not isinstance(item, dict) or (item.get("state") in {None, "pending"} and not item.get("started_at")):
                    # 没有任何流程上报的节点就是没有执行，不能因为任务整体
                    # 成功/部分成功就在 UI 上伪装成“成功 0 秒”。
                    item = {
                        **(item if isinstance(item, dict) else {}),
                        "state": "skipped",
                        "detail": "该步骤未执行",
                        "evidence": "not_executed",
                        "transition_id": uuid.uuid4().hex,
                        "occurred_at": now,
                    }
                    steps[key] = item
                    continue
                # 已由具体流程上报的终态不能被任务级 success 覆盖；例如账号
                # 注册成功但 Codex 授权失败时，仍应保留失败节点供 UI 提示。
                if item.get("state") not in {"skipped", "success", "failed", "stopped"}:
                    item["state"] = "pending"
                    item["evidence"] = "unconfirmed"
                    item["detail"] = "任务已结束，缺少该步骤的完成记录"
                    item["transition_id"] = uuid.uuid4().hex
                    item["occurred_at"] = now
                    item["event_time_known"] = True
                steps[key] = item
        else:
            terminal_state = "stopped" if failure_state == "stopped" else "failed"
            # 套餐查询可能在 Codex 失败后继续成功。此时当前节点已经是 plan_check，
            # 不能把它误改成失败；优先保留流程中真正失败/停止的节点。
            failed_key = next((
                key for key in work_stage_keys
                if isinstance(steps.get(key), dict)
                and steps[key].get("state") in {"failed", "stopped"}
            ), None)
            target_key = failed_key or (current if current != "complete" else "email")
            item = steps.get(target_key)
            if not isinstance(item, dict):
                item = {"started_at": now}
            if item.get("state") not in {"failed", "stopped", "success", "skipped"}:
                item["state"] = terminal_state
                item["evidence"] = "last_activity"
                item["transition_id"] = uuid.uuid4().hex
                item["occurred_at"] = now
                item["completed_at"] = now
            if detail is not None and not item.get("detail"):
                item["detail"] = str(detail)[:300]
            steps[target_key] = item

            # 失败节点之后、又没有流程上报的步骤均未执行。显式补成 skipped，
            # 避免终态任务仍显示一串“待执行”的编号节点。
            target_index = work_stage_keys.index(target_key)
            for key in work_stage_keys[target_index + 1:]:
                later = steps.get(key)
                if isinstance(later, dict) and later.get("state") not in {None, "pending"}:
                    continue
                steps[key] = {
                    **(later if isinstance(later, dict) else {}),
                    "state": "skipped",
                    "detail": "前置步骤未完成，未执行",
                    "evidence": "not_executed",
                    "transition_id": uuid.uuid4().hex,
                    "occurred_at": now,
                }

        complete_state = "success" if success else ("stopped" if failure_state == "stopped" else "failed")
        complete_item = steps.get("complete")
        if not isinstance(complete_item, dict):
            complete_item = {}
        complete_item.update({
            "state": complete_state,
            "transition_id": uuid.uuid4().hex,
            "occurred_at": now,
            "evidence": "run_status",
            "started_at": overall_started_at,
            "completed_at": now,
            "detail": (
                "任务已完成"
                if success
                else str(detail or ("任务已停止" if complete_state == "stopped" else "任务失败"))[:300]
            ),
        })
        steps["complete"] = complete_item
        mutation.changes = {
            "progress_stage": "complete",
            "progress_steps": steps,
            "progress_updated_at": now,
            "progress_contract_version": 2,
            **({"failure_stage": target_key} if not success else {}),
        }
        if status is not None:
            # 与 update_job 的增量规则一致，空字符串清除上条线路错误，未提供的字段原样保留。
            result = {"status": status, "email": email, "account_id": account_id,
                      "error_message": error, "completed_at": now}
            mutation.changes.update({key: value for key, value in result.items() if value is not None})
        mutation.payload = {"transitions": [
            transition_payload(key, item) for key, item in steps.items()
            if isinstance(item, dict) and item.get("transition_id") != previous_ids.get(key)
        ]}
