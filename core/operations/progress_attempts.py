"""阶段事件记录与失败尝试归并。"""
from __future__ import annotations

from typing import Any

from core.operations.progress_events import (
    _event_completed_time,
    _event_detail,
    _event_id,
    _event_time,
    _safe_message,
    _time_value,
)
from core.operations.progress_steps import _append_unique, _child, _state_after_attempt, _update_first_started
from core.operations.stages import stage_label


def _record(item: dict[str, Any], event: dict[str, Any], state: str, *, raw: str, child_id: str | None, order: int) -> dict[str, Any]:
    detail = _event_detail(event)
    event_id = _event_id(event)
    timestamp = _event_time(event)
    message = _safe_message(detail.get("message") or event.get("message") or detail.get("error_message"))
    evidence = str(detail.get("evidence") or ("explicit" if event_id or detail.get("step_id") else "legacy"))
    observed = evidence not in {"not_executed", "unobserved"}
    if not observed:
        timestamp = None
    attempt = {"event_id": event_id, "event_uuid": event.get("event_uuid"), "transition_id": event.get("transition_id"), "state": state, "raw_stage": raw, "raw_stage_label": stage_label(raw), "event_type": event.get("event_type"), "created_at": timestamp, "message": message, "evidence": evidence}
    if observed:
        attempt["event_time_known"] = timestamp is not None
    if observed and detail.get("started_at") is not None:
        attempt["started_at"] = str(detail["started_at"])
    if observed and detail.get("completed_at") is not None:
        attempt["completed_at"] = str(detail["completed_at"])
    if detail.get("partial_success") is True:
        attempt["partial_success"] = True
    for key in ("duration_ms", "wait_reason", "error_code", "state_before", "state_after", "transition_id", "child_task_id", "child_run_id", "child_task_type", "failure_stage", "failure_event_id", "failure_message", "route_attempt_no", "step_instance_id", "execution_id", "parallel_group", "country"):
        if key == "duration_ms" and not observed:
            continue
        if detail.get(key) is not None:
            attempt[key] = detail[key]
    target = item
    if child_id:
        target = next((child for child in item["children"] if child["id"] == child_id), None)
        if target is None:
            target = _child(child_id)
            item["children"].append(target)
        attempt["step_id"] = child_id
    target["attempts"].append(attempt)
    _append_unique(target["event_ids"], event_id)
    target["last_event_id"] = event_id or target.get("last_event_id")
    target["evidence"] = evidence
    target["reason"] = None if evidence not in {"not_executed", "unconfirmed", "unobserved"} else message or "阶段记录不足，结果未确认"
    if observed:
        target["observed_order"] = order if target.get("observed_order") is None else target["observed_order"]
    if timestamp:
        # 完成回执只提供结束时刻；没有开始事件或明确 started_at 时保持未知。
        if state not in {"success", "failed", "skipped", "stopped"}:
            target["started_at"] = target.get("started_at") or timestamp
        if state in {"success", "failed", "skipped", "stopped"}:
            target["completed_at"] = _event_completed_time(event) or timestamp
    if observed and detail.get("started_at"):
        candidate_start = str(detail["started_at"])
        previous_time, candidate_time = _time_value(target.get("started_at")), _time_value(candidate_start)
        if previous_time is None or (candidate_time is not None and candidate_time < previous_time):
            target["started_at"] = candidate_start
    if observed:
        _update_first_started(target, target.get("started_at"))
    if observed and detail.get("completed_at"):
        target["completed_at"] = str(detail["completed_at"])
    if state in {"success", "failed", "skipped", "stopped"} and not target.get("started_at"):
        target["duration_ms"] = None
    elif observed and detail.get("duration_ms") is not None:
        target["duration_ms"] = detail.get("duration_ms")
    elif target.get("started_at") and target.get("completed_at"):
        start, end = _time_value(target["started_at"]), _time_value(target["completed_at"])
        if start is not None and end is not None and end > start:
            target["duration_ms"] = max(0, int((end - start) * 1000))
    if message:
        target["message"] = message
    _state_after_attempt(target, state)
    if child_id:
        # 主步骤 attempts 是稳定的审计视图；子阶段转移同时保存在父项，
        # 调用方无需了解分支结构即可检查实际执行。
        item["attempts"].append(dict(attempt))
        item["event_ids"] = list(dict.fromkeys([*item.get("event_ids", []), event_id])) if event_id else item.get("event_ids", [])
        item["last_event_id"] = event_id or item.get("last_event_id")
        item["evidence"] = evidence
        item["reason"] = target["reason"]
        if observed:
            item["observed_order"] = order if item.get("observed_order") is None else item["observed_order"]
        if target.get("started_at"):
            target_start = _time_value(target["started_at"])
            item_start = _time_value(item.get("started_at"))
            if not item.get("started_at") or (target_start is not None and item_start is not None and target_start < item_start):
                item["started_at"] = target["started_at"]
            if observed:
                _update_first_started(item, item.get("started_at"))
        if target.get("completed_at"):
            target_end = _time_value(target["completed_at"])
            item_end = _time_value(item.get("completed_at"))
            if not item.get("completed_at") or (target_end is not None and item_end is not None and target_end > item_end):
                item["completed_at"] = target["completed_at"]
        if state in {"success", "failed", "skipped", "stopped"} and not item.get("started_at"):
            item["duration_ms"] = None
        elif observed and detail.get("duration_ms") is not None:
            item["duration_ms"] = detail.get("duration_ms")
        elif item.get("started_at") and item.get("completed_at"):
            start, end = _time_value(item["started_at"]), _time_value(item["completed_at"])
            if start is not None and end is not None and end > start:
                item["duration_ms"] = max(0, int((end - start) * 1000))
        if message:
            item["message"] = message
        _state_after_attempt(item, state)
    return attempt


def _unrecovered_failures(attempts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """保留未恢复的失败；协议回退成功可以关闭同一业务操作的失败。"""
    candidates = []
    for attempt in attempts:
        if attempt.get("state") != "failed" or attempt.get("evidence") not in {"explicit", "unconfirmed", "legacy"}:
            continue
        confirming = {
            "set_twofa": {"twofa", "twofa_result", "set_twofa", "twofa_remote_confirm"},
            "set_password": {"set_password", "password_remote_confirm"},
            "password_completion": {"password_completion", "credential_completion"},
        }.get(attempt.get("main_step_id"), {attempt.get("main_step_id")})
        later = [value for value in attempts if value.get("main_step_id") == attempt.get("main_step_id")
                 and value.get("sequence", 0) > attempt.get("sequence", 0)
                 and (value.get("child_step_id") == attempt.get("child_step_id") or value.get("raw_stage") in confirming)]
        if not any(value.get("state") == "success" for value in later):
            candidates.append(attempt)
    return candidates
