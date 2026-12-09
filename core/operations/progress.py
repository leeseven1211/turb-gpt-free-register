# -*- coding: utf-8 -*-
"""统一任务进度、阶段快照和失败摘要投影。

任务执行器可以继续写自己的 raw stage，但快照只从
``core.operations.stages.flow_for`` 取得业务模板。事件是阶段事实，run status
只决定结果栏的远端状态；它不会把尚未收口的阶段批量涂成成功或失败。
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any, Iterable

from core.operations.run_log import redact_text
from core.operations.presentation import diagnostic_failure
from core.operations.runtime import DIAGNOSTIC_OBSERVATION_EVENT_TYPE
from core.operations.stages import (
    PASSWORD_COMPLETION_STAGES,
    PASSWORD_RESET_AUTH_STAGES,
    PASSWORD_RESET_SUB_STAGES,
    REGISTRATION_AUTH_STAGES,
    STAGES,
    TASK_TEMPLATES,
    flow_for,
    is_task_lifecycle_stage,
    normalize_stage,
    normalize_step_state,
    resolve_step,
    stage_label,
    stage_presentation_for,
)


_CHILD_LABELS = {
    "preflight": "刷新前预检", "network": "分配刷新网络",
    "nested_live_check": "内联查活收尾",
    "device_replay": "设备证据重放", "refresh_at": "改密前刷新会话", "pre_login": "改密前登录准备",
    "login": "打开并提交登录邮箱", "login_password": "账号密码",
    "login_mfa": "登录 MFA", "email_otp": "验证邮箱验证码",
    "mfa_challenge": "验证 TOTP MFA", "session_token": "确认登录会话",
    "password_reset": "重置密码验证", "password_reset_otp": "验证重置验证码",
    "send_otp": "发送重置验证码", "wait_otp": "等待重置验证码",
    "validate_otp": "校验重置验证码", "reset": "提交新密码",
    "password_authentication": "验证新密码会话", "credential_writeback": "保存新会话凭据",
    "credential_readback": "读回账号凭据", "private_session_readback": "读回私有协议会话",
    "business_verification": "核验新 AT 业务身份", "credential_completion": "完成改密收尾",
    "protocol_attempt": "协议尝试", "browser_fallback": "浏览器回退",
    "password_checkpoint": "保存密码检查点", "password_remote_confirm": "确认远端密码结果",
    "twofa_checkpoint": "保存 2FA 检查点", "twofa_remote_confirm": "确认 2FA 已启用",
    "dispatch": "已提交独立任务", "account_setup": "账号配置任务", "change_email_begin": "发送换绑验证码",
    "change_email_verify": "确认新邮箱", "recent_login": "Recent Login 重认证",
    "new_email_otp": "验证新邮箱验证码",
}
_ACTIVE_PROGRESS_STATUSES = {"queued", "running", "stopping", "cancelling", "settling", "waiting"}


def _safe_message(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return redact_text(str(value), 500)


def _event_detail(event: dict[str, Any]) -> dict[str, Any]:
    detail = event.get("detail")
    return detail if isinstance(detail, dict) else {}


def _event_id(event: dict[str, Any]) -> str | None:
    value = event.get("event_id") or event.get("id") or event.get("transition_id") or event.get("event_uuid") or event.get("source_id")
    return str(value) if value is not None else None


def _event_run_id(event: dict[str, Any]) -> str | None:
    """返回事件所属 Run；没有该字段的旧事件保持兼容。"""
    value = event.get("run_id") or event.get("operation_run_id")
    return str(value) if value is not None else None


def _event_route_attempt_no(event: dict[str, Any]) -> int | None:
    detail = _event_detail(event)
    value = detail.get("route_attempt_no")
    if value is None:
        value = event.get("route_attempt_no")
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def _event_is_job_level(event: dict[str, Any]) -> bool:
    """任务级准备与收尾证据不依赖某一条线路。"""
    detail = _event_detail(event)
    return bool(
        detail.get("job_level") is True
        or str(detail.get("scope") or detail.get("route_scope") or "").strip().lower() in {"job", "task"}
        # 注册收尾记录保存任务整体起止时间，兼容未显式标记任务级的历史记录。
        or (_raw_stage(event) == "complete" and detail.get("evidence") == "run_status")
    )


def _event_state(event: dict[str, Any]) -> str | None:
    detail = _event_detail(event)
    state = normalize_step_state(detail.get("step_state") or detail.get("state_after"))
    if state:
        return state
    event_type = str(event.get("event_type") or "")
    if event_type.startswith("stage."):
        return normalize_step_state(event_type.removeprefix("stage."))
    return None


def _raw_stage(event: dict[str, Any]) -> str:
    return normalize_stage(_original_stage(event))


def _original_stage(event: dict[str, Any]) -> str:
    return str(_event_detail(event).get("raw_stage") or event.get("raw_stage") or event.get("stage") or "event").strip()


def _event_time(event: dict[str, Any]) -> str | None:
    """事件发生时间与阶段开始时间分开，完成事件不能显示成开始时刻。"""
    detail = _event_detail(event)
    if event.get("event_time_known", detail.get("event_time_known")) is False:
        return None
    for key in ("created_at", "captured_at", "timestamp", "ts"):
        if event.get(key):
            return str(event[key])
    for key in ("occurred_at", "captured_at", "created_at", "completed_at", "started_at"):
        if detail.get(key):
            return str(detail[key])
    return None


def _event_order_time(event: dict[str, Any]) -> str | None:
    detail = _event_detail(event)
    value = detail.get("started_at") or event.get("created_at") or event.get("captured_at") or event.get("timestamp") or event.get("ts")
    return str(value) if value else None


def _event_completed_time(event: dict[str, Any]) -> str | None:
    detail = _event_detail(event)
    value = detail.get("completed_at") or event.get("created_at") or event.get("captured_at") or event.get("timestamp") or event.get("ts")
    return str(value) if value else None


def _time_value(value: Any) -> float | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError, OverflowError):
        return None


def _step(item: dict[str, Any], *, planned: bool = True) -> dict[str, Any]:
    step_id = str(item.get("id") or item.get("step_id") or "result")
    return {
        "id": step_id, "step_id": step_id, "label": item.get("label") or step_id,
        "group": item.get("group", "other"), "raw_stages": list(item.get("raw_stages") or [step_id]),
        "depends_on": list(item.get("depends_on") or []),
        "state": "pending", "display_status": "pending", "active": False,
        "reason": "记录不足/未执行" if planned else None, "children": [], "attempts": [],
        "event_ids": [], "last_event_id": None, "started_at": None,
        "completed_at": None, "duration_ms": None, "message": None,
        "evidence": "unobserved" if planned else "explicit", "observed_order": None,
        "step_instances": [],
    }


def _child(child_id: str) -> dict[str, Any]:
    return {
        "id": child_id, "step_id": child_id, "label": _progress_child_label(child_id),
        "state": "pending", "display_status": "pending", "active": False,
        "reason": "记录不足/未执行", "attempts": [], "event_ids": [], "last_event_id": None,
        "started_at": None, "completed_at": None, "duration_ms": None, "message": None,
        "evidence": "unobserved", "observed_order": None, "step_instances": [],
    }


def _template(task_type: str, run: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    return [_step(item) for item in flow_for(task_type, run)]


def _child_id(raw_stage: str, detail: dict[str, Any]) -> str | None:
    explicit = str(detail.get("child_step_id") or detail.get("child_id") or "").strip()
    if explicit:
        return explicit
    if raw_stage in {
        "login", "login_password", "login_mfa", "email_otp", "mfa_challenge",
        "password_reset", "password_reset_otp", "recent_login", "new_email_otp",
        "credential_confirm", "credential_persist", "account_setup",
        *PASSWORD_RESET_AUTH_STAGES, *PASSWORD_RESET_SUB_STAGES, *PASSWORD_COMPLETION_STAGES,
    }:
        return raw_stage
    if raw_stage == "token":
        return "session_token"
    driver = str(detail.get("driver") or "").strip().lower()
    if driver in {"browser_fallback", "browser-fallback"}:
        return "browser_fallback"
    return None


def _progress_child_label(child_id: str) -> str:
    return _CHILD_LABELS.get(child_id) or stage_label(child_id)


def _progress_child_id(task_type: str, step_id: str, stage: str, original_stage: str, detail: dict[str, Any]) -> str | None:
    child_id = _child_id(stage, detail) if step_id != "result" else None
    if task_type in {"registration", "registration_resume"} and step_id == "authenticate" and stage in REGISTRATION_AUTH_STAGES:
        child_id = child_id or stage
    if step_id == "set_twofa" and stage in {"twofa", "twofa_result"}:
        return "twofa_remote_confirm" if original_stage == "twofa_result" else (
            "browser_fallback" if str(detail.get("driver") or "").lower() == "browser_fallback" else "protocol_attempt"
        )
    if step_id == "set_password" and detail.get("checkpoint"):
        return "password_checkpoint"
    return child_id


def _find_step(steps: list[dict[str, Any]], step_id: str) -> dict[str, Any] | None:
    return next((item for item in steps if item["id"] == step_id), None)


def _raw_to_main(
    task_type: str, raw: str, detail: dict[str, Any], steps: list[dict[str, Any]],
    resolutions: dict[tuple[str, str], str | None] | None = None,
) -> str | None:
    if resolutions is None:
        resolved = resolve_step(task_type, raw, detail)
    else:
        # 默认模板映射只取原始阶段和显式步骤 ID，当前计划的过滤仍按各自快照执行。
        explicit = str(detail.get("main_step_id") or detail.get("step_id") or "").strip()
        key = (raw, explicit)
        if key not in resolutions:
            resolutions[key] = resolve_step(task_type, raw, {"main_step_id": explicit})
        resolved = resolutions[key]
    return resolved if resolved and _find_step(steps, resolved) else None


def _state(item: dict[str, Any], value: str, *, reason: str | None = None, display: str | None = None) -> None:
    item["state"] = value
    item["display_status"] = display or value
    item["active"] = value == "running"
    if reason:
        item["reason"] = reason


def _state_after_attempt(item: dict[str, Any], value: str) -> None:
    """更新聚合步骤状态，避免 skip 覆盖已确认的失败。"""
    if item.get("state") in {"failed", "success", "running"} and value == "skipped":
        return
    _state(item, value)


def _append_unique(values: list[Any], value: Any) -> None:
    if value is not None and value not in values:
        values.append(value)


def _update_first_started(node: dict[str, Any], candidate: str | None) -> None:
    """跨多实例保留某步骤最早观测到的开始时间，避免重试实例把前序步骤排到后面。"""
    if not candidate:
        return
    candidate_time = _time_value(candidate)
    previous = node.get("_first_started_at")
    previous_time = _time_value(previous)
    if previous is None or (candidate_time is not None and (previous_time is None or candidate_time < previous_time)):
        node["_first_started_at"] = candidate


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


def _add_unknown(steps: list[dict[str, Any]], raw: str) -> dict[str, Any]:
    normalized = normalize_stage(raw or "event")
    base = "unknown:" + normalized
    existing = _find_step(steps, base)
    if existing is not None:
        return existing
    step_id, suffix = base, 2
    while _find_step(steps, step_id):
        step_id = f"{base}:{suffix}"
        suffix += 1
    label = stage_label(raw) if normalized in STAGES else f"未知阶段：{raw or 'event'}"
    item = _step({"id": step_id, "label": label, "group": "unknown", "raw_stages": [raw or "event"]}, planned=False)
    item["reason"] = "模板未定义，保留原始阶段"
    item["evidence"] = "explicit"
    result_index = next((index for index, value in enumerate(steps) if value["id"] == "result"), len(steps))
    steps.insert(result_index, item)
    return item


def _status_for_run(run: dict[str, Any]) -> tuple[str, str]:
    status = str(run.get("status") or "").strip().lower()
    if status == "success":
        return "success", "success"
    if status == "partial_success":
        return "success", "partial_success"
    if status in {"request_unknown", "unknown", "manual_reconcile", "password_confirmation_pending", "attention_required"}:
        return "pending", status
    if status in {"cancelled", "canceled", "stopped", "interrupted", "failed", "deactivated", "unsupported"}:
        return "failed", status
    if status in {"queued", "running", "stopping", "cancelling", "settling", "waiting"}:
        return "pending", status or "pending"
    return "pending", status or "pending"


def _child_tasks(summary: dict[str, Any]) -> list[dict[str, Any]]:
    """统一父任务的子任务引用，兼容旧补全流程的命名摘要。"""
    values = summary.get("child_tasks") or []
    values = list(values.values()) if isinstance(values, dict) else values if isinstance(values, list) else []
    children = [dict(value) if isinstance(value, dict) else {"task_id": value} for value in values if isinstance(value, (dict, int, str))]
    for key, task_type in (("refresh_token", "token_refresh"), ("refresh_at", "token_refresh"), ("account_setup", "account_setup_retry"), ("codex", "codex_retry")):
        child = summary.get(key)
        if isinstance(child, dict) and child.get("task_id") and not any(str(value.get("task_id")) == str(child["task_id"]) for value in children):
            children.append({"task_type": task_type, **child})
    child = summary.get("child_result")
    if isinstance(child, dict) and child.get("task_id"):
        found = next((value for value in children if str(value.get("task_id")) == str(child["task_id"])), None)
        payload = {"status": summary.get("child_status"), **child}
        if found is None:
            children.append(payload)
        else:
            found.update(payload)
    return children


def _retry_evidence(attempts: list[dict[str, Any]]) -> dict[str, Any]:
    """同一 raw/子阶段重复进入才是重试；多个正常子阶段不计为尝试次数。"""
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for attempt in attempts:
        if attempt.get("evidence") in {"not_executed", "unobserved", "inferred"} or attempt.get("late_terminal_running"):
            continue
        key = (str(attempt.get("child_step_id") or ""), normalize_stage(attempt.get("raw_stage")), str(attempt.get("country") or ""))
        grouped.setdefault(key, []).append(attempt)
    count = 1
    recovered = False
    evidence_ids: list[str] = []
    for values in grouped.values():
        group_count = 1
        failed = False
        failed_instance = None
        repeated = False
        for value in values:
            state = value.get("state")
            distinct_instance = failed_instance and value.get("step_instance_id") and failed_instance != value["step_instance_id"]
            if failed and (state == "running" or (state == "success" and distinct_instance)):
                group_count += 1
                repeated = True
                failed = False
            if state == "failed":
                failed = True
                failed_instance = value.get("step_instance_id")
            elif state == "success":
                recovered = recovered or repeated
                failed = False
        if group_count > 1 or repeated:
            for value in values:
                if value.get("event_id") is not None:
                    _append_unique(evidence_ids, str(value["event_id"]))
        count = max(count, group_count)
    # 后续回退成功可能使用另一个 raw stage；沿用既有恢复判据，且必须
    # 真有失败与后续成功，不能把多个 running 状态或多个子阶段当作重试。
    failures = [value for value in attempts if value.get("state") == "failed" and value.get("evidence") == "explicit"]
    unresolved = _unrecovered_failures(attempts)
    security_recovery = any(value.get("main_step_id") in {"set_password", "set_twofa"} for value in failures)
    if security_recovery and not unresolved and any(value.get("state") == "success" for value in attempts):
        recovered = True
        count = max(count, 2)
        for value in attempts:
            if value.get("event_id") is not None and value.get("state") in {"failed", "success"}:
                _append_unique(evidence_ids, str(value["event_id"]))
    return {"state": "recovered" if recovered and not unresolved else "observed" if count > 1 else "unknown",
            "attempt_count": count if count > 1 else None, "event_ids": evidence_ids}


def _child_dispatch_step(task_type: str | None) -> str | None:
    if task_type in {"token_refresh", "refresh_token", "live_check"}:
        return "refresh_dispatch"
    if task_type in {"account_setup", "account_setup_retry", "password_setup", "password_change", "password_reset_required", "twofa_setup", "twofa_change", "twofa_retry"}:
        return "account_setup_dispatch"
    if task_type == "codex_retry":
        return "codex_dispatch"
    return None


def _project_execution(steps: list[dict[str, Any]], task_type: str, run: dict[str, Any],
                       attempts: list[dict[str, Any]]) -> dict[str, Any]:
    """只读阶段关系。计划、依赖、观察顺序和实际并行证据互不替代。"""
    summary = run.get("result_summary") if isinstance(run.get("result_summary"), dict) else {}
    data = run.get("data") if isinstance(run.get("data"), dict) else {}
    config_value = run.get("config_snapshot") or data.get("config_snapshot")
    config = config_value if isinstance(config_value, dict) else {}
    plan_value = summary.get("planned_steps")
    planned = set(plan_value) if isinstance(plan_value, list) else None
    awaiting = set(summary.get("awaiting_steps") or [])
    continuation = set(summary.get("continuation_steps") or summary.get("deferred_steps") or [])
    child_targets: dict[str, list[dict[str, Any]]] = {}
    awaited_ids = {"refresh_at": "refresh_dispatch", "refresh_token": "refresh_dispatch",
                   "account_setup": "account_setup_dispatch", "codex": "codex_dispatch"}
    for child in _child_tasks(summary):
        step_id = str(child.get("step_id") or child.get("main_step_id") or _child_dispatch_step(child.get("task_type")) or "result")
        if task_type != "account_completion":
            step_id = "result"
        target = {key: child.get(key) for key in ("task_id", "run_id", "task_type", "status")}
        target["evidence"] = "result_summary"
        target["_awaiting"] = any(awaited_ids.get(key) == step_id for key in awaiting)
        child_targets.setdefault(step_id, []).append(target)
    if task_type == "account_completion":
        for key in awaiting:
            step_id = awaited_ids.get(key)
            if step_id and step_id not in child_targets:
                child_targets[step_id] = [{"task_id": None, "run_id": None, "task_type": None,
                                           "status": None, "evidence": "awaiting_steps", "_awaiting": True}]
    all_targets = [value for values in child_targets.values() for value in values]
    by_id = {item["id"]: item for item in steps}
    by_step: dict[str, list[dict[str, Any]]] = {}
    for attempt in attempts:
        by_step.setdefault(str(attempt.get("main_step_id") or ""), []).append(attempt)
    parallel_members: dict[str, set[str]] = {}
    for item in steps:
        metadata = stage_presentation_for(task_type, item["id"])
        observed = by_step.get(item["id"], [])
        condition = None
        if metadata["condition_label"]:
            state, evidence = "unknown", "unobserved"
            config_key = metadata["condition_config"]
            if config_key and type(config.get(config_key)) is bool:
                state, evidence = ("met" if config[config_key] else "not_met"), "config_snapshot"
            elif planned is not None and metadata["condition_plan"]:
                state = "met" if planned.intersection(metadata["condition_plan"]) else "not_met"
                evidence = "planned_steps"
            if metadata["kind"] == "child_task" and any(
                target.get("task_id") or target.get("run_id")
                for target in child_targets.get(item["id"], [])
            ):
                # 真实 child 引用证明该分派分支已经触发，即使旧计划漏项。
                # 只更正条件，不补造阶段事件、观察顺序或执行时间。
                state, evidence = "met", "result_summary"
            entered = next((value for value in reversed(observed)
                            if value.get("state") in {"running", "success", "failed"}
                            and value.get("evidence") not in {"unobserved", "not_executed", "inferred"}), None)
            if entered:
                state, evidence = "met", str(entered.get("evidence") or "explicit")
            elif state == "unknown" and observed and observed[-1].get("state") == "skipped" and observed[-1].get("evidence") not in {"unobserved", "inferred", "unconfirmed"}:
                state, evidence = "not_met", str(observed[-1].get("evidence") or "explicit")
            if task_type == "account_inspection" and item["id"] in {"network", "authenticate", "token", "plan_check"} and not observed:
                outcome = summary.get("inspection_outcome")
                if outcome in {"valid", "deleted_skipped", "deactivated_skipped"}:
                    state, evidence = "not_met", "result_summary"
                elif summary.get("invalid") is True and item["id"] in {"network", "authenticate", "token"}:
                    state, evidence = "met", "result_summary"
            if task_type == "sales_sync" and not entered and data.get("action") in {"list", "sync"}:
                selected = "sales_listing" if data["action"] == "list" else "sales_archive" if data.get("archive_only") else "sales_sync"
                state, evidence = ("met" if item["id"] == selected else "not_met"), "run_data"
            condition = {"label": metadata["condition_label"], "state": state, "evidence": evidence}
        targets = list(child_targets.get(item["id"], []))
        if item["id"] == "result":
            targets = all_targets
        elif task_type == "account_completion" and continuation.intersection(metadata["condition_plan"]) and not observed:
            targets = [value for value in all_targets if value["_awaiting"]]
        parent_open = str(run.get("status") or "").lower() in _ACTIVE_PROGRESS_STATUSES | {"partial_success"}
        child_states = {str(value.get("status") or "").lower() for value in targets}
        child_wait = parent_open and any(
            (value["_awaiting"] or str(run.get("status") or "").lower() == "waiting")
            and (str(value.get("status") or "").lower() in _ACTIVE_PROGRESS_STATUSES or not value.get("status"))
            for value in targets)
        dependencies = [by_id[value] for value in item.get("depends_on") or [] if value in by_id]
        if child_wait:
            dependency_state = "waiting"
        elif child_states.intersection({"failed", "deactivated", "attention_required", "request_unknown", "stopped", "cancelled"}):
            dependency_state = "blocked"
        elif targets and child_states <= {"success"}:
            dependency_state = "satisfied"
        elif not observed and dependencies and any(value.get("state") == "failed" for value in dependencies):
            dependency_state = "blocked"
        elif dependencies and len(dependencies) == len(item.get("depends_on") or []) and all(value.get("state") == "success" for value in dependencies):
            dependency_state = "satisfied"
        else:
            dependency_state = "unknown"
        # 只有事件显式提供并行组才输出；时间重叠、模板邻接和无依赖均不够。
        groups = {str(value["parallel_group"]) for value in observed
                  if value.get("evidence") not in {"unobserved", "not_executed", "inferred"}
                  and isinstance(value.get("parallel_group"), str) and value["parallel_group"]}
        group = next(iter(groups)) if len(groups) == 1 else None
        if group:
            parallel_members.setdefault(group, set()).add(item["id"])
        item["execution"] = {
            "kind": metadata["kind"], "condition": condition,
            "dependency_state": dependency_state,
            "waits_for": [{key: value for key, value in target.items() if not key.startswith("_")} for target in targets],
            "parallel_group": group, "retry": _retry_evidence(observed),
            "source": metadata["source"] if metadata["source"] != "unknown" else "event" if observed else "unknown",
        }
    for item in steps:
        group = item["execution"]["parallel_group"]
        if group and len(parallel_members[group]) < 2:
            item["execution"]["parallel_group"] = None
    return {"version": 1, "order_basis": "observed_events",
            "parallelism": "explicit" if any(len(values) > 1 for values in parallel_members.values()) else "unknown",
            "note": "阶段按已记录的发生顺序展示；条件、等待和重试分别标注，未确认的先后与并行关系保持未知。"}


def _result(steps: list[dict[str, Any]], run: dict[str, Any], observations: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    item = _find_step(steps, "result")
    assert item is not None
    complete = observations.get("result") or []
    run_status = str(run.get("status") or "").strip().lower()
    handoff = (run.get("result_summary") or {}).get("completion_handoff") or {}
    completion_waiting = run_status == "waiting" and bool(handoff)
    authoritative = {"success", "partial_success", "failed", "stopped", "cancelled", "canceled", "interrupted", "attention_required", "request_unknown", "unknown", "manual_reconcile", "password_confirmation_pending", "deactivated", "unsupported"}
    if complete and run_status not in authoritative and not completion_waiting:
        _state(item, complete[-1]["state"])
        item["reason"] = None
    else:
        state, display = _status_for_run(run)
        _state(item, state, display=display)
        item["evidence"] = "run_status" if run.get("status") else "unobserved"
        item["reason"] = "run status 仅描述结果，阶段没有完整事件" if run.get("status") else "记录不足/未执行"
    children = []
    for child in _child_tasks(run.get("result_summary") or {}):
        if isinstance(child, dict):
            children.append({key: _safe_message(child.get(key)) if key == "error_message" else child.get(key) for key in ("task_id", "run_id", "task_type", "status", "accepted", "busy", "failure_stage", "failure_event_id", "error_code", "error_message") if child.get(key) is not None})
        elif isinstance(child, (int, str)):
            children.append({"task_id": child})
    outcome = {"status": item["display_status"], "state": item["state"], "message": _safe_message(run.get("message") or run.get("error_message") or handoff.get("message")) or "", "child_tasks": children}
    if run_status not in authoritative and not complete:
        # 整体任务正在执行，不代表末尾的结果阶段已经开始。
        _state(item, "pending", reason="等待前序步骤结束")
        item["evidence"] = "unobserved"
    return outcome


def _skip_disabled_registration_steps(steps: list[dict[str, Any]], task_type: str, run: dict[str, Any], recorded_steps: set[str]) -> None:
    """按本次执行保存的开关提前隐藏分支，已发生的执行证据优先。"""
    if task_type not in {"registration", "registration_resume"}:
        return
    data = run.get("data") if isinstance(run.get("data"), dict) else {}
    config = run.get("config_snapshot") or data.get("config_snapshot")
    if not isinstance(config, dict):
        return
    for step_id, key in (("codex", "codex_enabled"), ("set_twofa", "twofa_enabled"), ("plan_check", "plan_check_enabled")):
        item = _find_step(steps, step_id)
        if config.get(key) is False and item and step_id not in recorded_steps and not item.get("started_at"):
            _state(item, "skipped", reason="本次任务配置未启用该步骤")
            item["evidence"] = "config_snapshot"


def _current(steps: list[dict[str, Any]], activity: list[dict[str, Any]], run_status: str = "") -> dict[str, Any] | None:
    if str(run_status or "").lower() in {"success", "partial_success", "failed", "stopped", "cancelled", "canceled", "interrupted", "attention_required", "request_unknown", "unknown", "manual_reconcile", "password_confirmation_pending", "deactivated", "unsupported"}:
        return None
    latest = next((value for value in reversed(activity) if value.get("main_step_id") != "result"), None)
    if not latest:
        return None
    item = _find_step(steps, latest["main_step_id"])
    if item is None:
        return None
    child = next((value for value in item.get("children", []) if value["id"] == latest.get("child_step_id")), None)
    current: dict[str, Any] = {
        "step_id": item["id"],
        "child_step_id": child["id"] if child else None,
        "child_label": child["label"] if child else None,
        "label": child["label"] if child else item["label"],
        "raw_stage": latest.get("raw_stage"),
        "event_id": latest.get("event_id"),
        "state": latest.get("state"),
        "evidence": latest.get("evidence"),
    }
    if (
        latest.get("state") in {"success", "skipped"}
        and not any(step.get("state") == "running" for step in steps if step["id"] != "result")
    ):
        current_index = next((idx for idx, step in enumerate(steps) if step["id"] == item["id"]), -1)
        next_item = next(
            (
                step for step in steps[current_index + 1 :]
                if step["id"] != "result"
                and step.get("state") == "pending"
                and step.get("display_status") not in {"skipped", "not_executed"}
            ),
            None,
        )
        if next_item is not None:
            current["next_step_id"] = next_item["id"]
            current["next_label"] = next_item["label"]
    return current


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
        step_id = resolve_step(task_type, stage, item, run)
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
        step_id = resolve_step(task_type, stage, run=run) or stage
    else:
        return {}
    return {"failure": {"step_id": step_id, "stage": stage, "label": labels.get(step_id, stage_label(stage))}}


def _roxy_login_failure_error(run: dict[str, Any], chosen: dict[str, Any], events: Iterable[dict[str, Any]]) -> str | None:
    """只读取当前登录失败事件或同一 Run 的错误，不改变阶段事实。"""
    login_stages = {"authenticate", "login", "login_password"}
    chosen_stage = normalize_stage(chosen.get("raw_stage"))
    if chosen_stage not in login_stages or any(chosen.get(key) for key in ("child_task_id", "child_run_id", "child_task_type")):
        return None
    event_id = chosen.get("event_id")
    if event_id is not None:
        for event in reversed(list(events)):
            if (_event_id(event) != str(event_id) or _raw_stage(event) != chosen_stage
                    or _event_state(event) != "failed"):
                continue
            detail = _event_detail(event)
            if any(detail.get(key) for key in ("child_task_id", "child_run_id", "child_task_type")):
                continue
            for fields in (detail, detail.get("fields"), event.get("fields")):
                if isinstance(fields, dict) and fields.get("error"):
                    return _safe_message(fields["error"])
    summary = run.get("result_summary") or {}
    data = run.get("data") if isinstance(run.get("data"), dict) else {}
    saved_stage = run.get("failure_stage") or data.get("failure_stage") or summary.get("failure_stage")
    if saved_stage and normalize_stage(saved_stage) not in login_stages | {"complete"}:
        return None
    return _safe_message(run.get("error_message"))


def _failure(task_type: str, run: dict[str, Any], attempts: list[dict[str, Any]], activity: list[dict[str, Any]], events: Iterable[dict[str, Any]] = ()) -> dict[str, Any] | None:
    candidates = _unrecovered_failures(attempts)
    explicit_failure = bool(candidates)
    chosen = candidates[-1] if candidates else next((value for value in reversed(attempts)
        if value.get("evidence") == "summary_receipt" and value.get("state") == "failed"), None)
    if (
        chosen is not None
        and (
            (chosen.get("child_step_id") is None and normalize_stage(chosen.get("raw_stage")) == chosen.get("main_step_id"))
            or normalize_stage(chosen.get("raw_stage")) == "nested_live_check"
        )
    ):
        # 外层步骤或内联查活收尾闭合事件紧跟在具体子步骤失败之后时，保留更精确的子阶段定位。
        concrete_child = next(
            (
                value for value in reversed(candidates)
                if value.get("main_step_id") == chosen.get("main_step_id")
                and value.get("child_step_id") is not None
                and normalize_stage(value.get("raw_stage")) not in {chosen.get("main_step_id"), "nested_live_check"}
            ),
            None,
        )
        if concrete_child is not None:
            chosen = concrete_child
    status = str(run.get("status") or "").strip().lower()
    summary = run.get("result_summary") or {}
    data = run.get("data") if isinstance(run.get("data"), dict) else {}
    child_failure = None
    for owner in (summary, data, run):
        for key in ("child_results", "child_tasks", "child_result"):
            values = _child_tasks(owner) if key == "child_tasks" and isinstance(owner, dict) else owner.get(key) if isinstance(owner, dict) else None
            values = [dict(values, status=values.get("status") or owner.get("child_status"))] if key == "child_result" and isinstance(values, dict) else list(values.values()) if isinstance(values, dict) else values if isinstance(values, list) else []
            for child in values:
                if not isinstance(child, dict) or str(child.get("status") or child.get("state") or "").lower() not in {"failed", "error", "attention_required", "request_unknown"}:
                    continue
                child_failure = {
                    "main_step_id": child.get("step_id") or child.get("main_step_id") or ("account_setup_dispatch" if child.get("task_type") in {"account_setup", "account_setup_retry", "password_setup", "password_change", "password_reset_required", "twofa_setup", "twofa_change", "twofa_retry"} else "refresh_dispatch" if child.get("task_type") in {"token_refresh", "refresh_token"} else "codex_dispatch" if child.get("task_type") == "codex_retry" else "result"),
                    "raw_stage": child.get("failure_stage") or child.get("stage") or child.get("raw_stage") or child.get("task_type") or "child_task",
                    "error_code": child.get("error_code"), "child_task_type": child.get("task_type"), "child_task_id": child.get("task_id"), "child_run_id": child.get("run_id"),
                    "event_id": child.get("event_id") or child.get("failure_event_id"),
                    "state": "failed", "message": _safe_message(child.get("message") or child.get("error_message") or child.get("error")), "evidence": "inferred",
                    "reconcile_required": bool(child.get("reconcile_required") or str(child.get("status") or "").lower() in {"attention_required", "request_unknown"}),
                }
                break
            if child_failure:
                break
        if child_failure:
            break
    reconcile = bool(summary.get("reconcile_required") or summary.get("requires_reconcile") or data.get("reconcile_required") or str(summary.get("outcome") or "").lower() == "request_unknown" or status in {"request_unknown", "unknown", "manual_reconcile", "password_confirmation_pending", "attention_required"})
    terminal = {"failed", "stopped", "cancelled", "canceled", "interrupted", "deactivated", "unsupported", "request_unknown", "unknown", "manual_reconcile", "password_confirmation_pending", "attention_required", "partial_success"}
    if chosen is None and child_failure is None and status not in terminal:
        return None
    if chosen is None and child_failure is None:
        if status in {"cancelled", "canceled", "stopped", "interrupted"}:
            return None
        if status == "partial_success" and not any((run.get("error_message"), summary.get("error_code"), summary.get("error_message"), summary.get("plan_check_error"))):
            return None
    if child_failure is not None and (chosen is None or chosen.get("child_task_id") or chosen.get("main_step_id") in {"plan", "result", "refresh_dispatch", "account_setup_dispatch", "codex_dispatch"}):
        chosen = child_failure
    evidence = chosen.get("evidence") if explicit_failure and chosen else "inferred"
    if evidence not in {"explicit", "inferred", "legacy", "unobserved", "unconfirmed"}:
        evidence = "explicit" if chosen else "inferred"
    if chosen is None:
        saved_stage = run.get("failure_stage") or data.get("failure_stage") or (summary.get("failure_stage") if isinstance(summary, dict) else None)
        if not saved_stage and task_type in {"c2a_scan", "c2a_session_reimport"}:
            saved_stage = summary.get("stage")
        saved_event_id = run.get("failure_event_id") or data.get("failure_event_id") or (summary.get("failure_event_id") if isinstance(summary, dict) else None)
        saved_message = run.get("message") or data.get("failure_message") or run.get("error_message")
        if (
            task_type == "extract_link" and saved_stage == "payment"
            and summary.get("mode") == "extract_only"
            and summary.get("extraction_status") == "failed"
            and summary.get("payment_status") == "not_started"
            and str(run.get("error_message") or saved_message or "").strip() == "平台提链失败"
        ):
            # 旧版仅提链任务把最后的跳过支付记为失败阶段；明确的业务摘要优先于该兜底记录。
            chosen = {
                "main_step_id": "extract_link", "raw_stage": "extraction", "label": stage_label("extraction"),
                "event_id": None, "state": "failed", "message": "平台提链失败", "evidence": "inferred",
            }
        elif saved_stage or saved_event_id:
            chosen = {"main_step_id": run.get("failure_step_id") or data.get("failure_step_id") or saved_stage or "result", "raw_stage": saved_stage or run.get("progress_stage") or "result", "event_id": saved_event_id, "state": "failed", "message": _safe_message(saved_message), "evidence": "inferred"}
        else:
            last_activity = next((value for value in reversed(activity) if value.get("main_step_id") != "result"), None)
            chosen = last_activity or {"main_step_id": run.get("progress_stage") or "result", "raw_stage": run.get("progress_stage") or "result", "event_id": None, "state": "failed", "message": _safe_message(run.get("message") or run.get("error_message")), "evidence": "inferred"}
    if chosen.get("child_task_id") and chosen.get("failure_stage"):
        chosen = {**chosen, "raw_stage": chosen["failure_stage"], "event_id": chosen.get("failure_event_id") or chosen.get("event_id"), "message": chosen.get("failure_message") or chosen.get("message")}
    reconcile = reconcile or bool(chosen.get("reconcile_required"))
    message = _safe_message(chosen.get("message") or run.get("message") or run.get("error_message"))
    try:
        from core.operations.errors import TaskErrorCode, classify_task_error
        error_code = chosen.get("error_code") or summary.get("error_code") or data.get("error_code") or run.get("error_code") or ""
        error_info = classify_task_error(message or str(error_code), stage=chosen.get("raw_stage"), task_type=chosen.get("child_task_type") or task_type, error_code=error_code, result_summary=summary, task_status=status)
        if (
            task_type == "codex_retry" and not explicit_failure and not child_failure
            and chosen.get("raw_stage") in {"network", "network_route"}
        ):
            terminal_error = run.get("error_message") or summary.get("message")
            terminal_info = classify_task_error(
                terminal_error, stage=chosen["raw_stage"], task_type=task_type,
                error_code=error_code, result_summary=summary, task_status=status,
            )
            if terminal_info and terminal_info["stage"] == "login" and terminal_info["code"] == TaskErrorCode.CONFIGURATION.value:
                # 领取成功事件不能充当本地认证失败的证据。
                chosen = {"raw_stage": "login"}
                message = _safe_message(terminal_error)
                error_info = terminal_info
        if task_type in {"token_refresh", "live_check"} and (error_info or {}).get("code") == "roxy_login_failed":
            classification_error = _roxy_login_failure_error(run, chosen, events)
            if classification_error:
                error_info = classify_task_error(classification_error, stage=chosen.get("raw_stage"), task_type=task_type, error_code=error_code, result_summary=summary, task_status=status)
    except (ImportError, TypeError):
        error_info = None
    explicit_step = str(chosen.get("main_step_id") or "").strip()
    stable_step = (
        explicit_step
        if chosen.get("child_task_type")
        else resolve_step(
            task_type,
            chosen.get("raw_stage"),
            {"main_step_id": explicit_step} if explicit_step else None,
            run=run,
        )
        or explicit_step
        or "result"
    )
    stable_label = chosen.get("label") if not explicit_step or stable_step == explicit_step else None
    if not stable_label:
        stable_label = (
            next((item.get("label") for item in flow_for(task_type, run) if item.get("id") == stable_step), None)
            or chosen.get("label")
        )
    return {"step_id": stable_step, "stage": chosen.get("raw_stage"), "label": stable_label or chosen.get("raw_stage"), "event_id": chosen.get("event_id"), "evidence": evidence, "message": message or "", "error_info": error_info, "reconcile_required": reconcile, "child_task_id": chosen.get("child_task_id"), "child_run_id": chosen.get("child_run_id")}


def _ordered_steps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = [value for value in steps if value["id"] == "result"]
    body = [value for value in steps if value["id"] != "result"]
    observed = [value for value in body if value.get("observed_order") is not None]
    planned = [value for value in body if value.get("observed_order") is None]
    def first_observed_time(value: dict[str, Any]) -> float | None:
        # 首次完成事件可参与观察顺序，但不能成为 started_at 的替代值。
        candidates = [value.get("_first_started_at"), value.get("started_at"),
                      *(attempt.get("created_at") for attempt in value.get("attempts", []))]
        return min((parsed for candidate in candidates if (parsed := _time_value(candidate)) is not None), default=None)

    observed.sort(key=lambda value: (
        first_observed_time(value) is None,
        first_observed_time(value) or 0,
        value["observed_order"],
    ))
    for index, value in enumerate(observed, 1):
        value["observed_order"] = index
    # 实际执行顺序只由观测决定；缺少记录的模板节点仍放回计划位置，
    # 避免“登录验证”已有记录时，把此前的网络和浏览器显示到流程末尾。
    template_order = {value["id"]: index for index, value in enumerate(body) if value.get("group") != "unknown"}
    ordered = list(observed)
    for value in planned:
        position = template_order.get(value["id"])
        next_index = next((index for index, candidate in enumerate(ordered)
                           if position is not None and template_order.get(candidate["id"], -1) > position), len(ordered))
        ordered.insert(next_index, value)
    return [*ordered, *result]


def _legacy_events(run: dict[str, Any]) -> list[dict[str, Any]]:
    """把旧 progress_steps/occurrences 只读补成投影事件。"""
    sources: list[Any] = []
    data = run.get("data") if isinstance(run.get("data"), dict) else {}
    summary = run.get("result_summary") if isinstance(run.get("result_summary"), dict) else {}
    for owner in (run, data, summary):
        for key in ("progress_steps", "occurrences", "route_attempts"):
            value = owner.get(key)
            if value:
                sources.append(value)
    # 先把嵌套历史复制成普通来源，避免在迭代中修改 sources。
    expanded: list[Any] = []
    for source in sources:
        if isinstance(source, list) and all(isinstance(value, dict) and (value.get("progress_steps") is not None or value.get("route_attempt_no") is not None) for value in source):
            for route in source:
                route_no = route.get("route_attempt_no")
                nested = route.get("progress_steps")
                if not isinstance(nested, dict):
                    continue
                for stage, raw_item in nested.items():
                    item = dict(raw_item) if isinstance(raw_item, dict) else {"state": raw_item}
                    item.setdefault("stage", stage)
                    if route_no is not None:
                        item.setdefault("route_attempt_no", route_no)
                    # 用单元素列表标记“这是一个步骤对象”，否则旧映射
                    # 适配会把 state/stage 等字段误当成阶段名。
                    expanded.append([item])
        else:
            expanded.append(source)
    result: list[dict[str, Any]] = []
    for source in expanded:
        entries = list(source.items()) if isinstance(source, dict) else list(source) if isinstance(source, (list, tuple)) else []
        for index, entry in enumerate(entries):
            if isinstance(source, dict):
                stage, value = entry
                item = dict(value) if isinstance(value, dict) else {"state": value}
                item.setdefault("stage", stage)
            elif isinstance(entry, dict):
                item = dict(entry)
            else:
                continue
            stage = item.get("stage") or item.get("raw_stage") or item.get("name")
            state = item.get("step_state") or item.get("state_after") or item.get("state") or item.get("status")
            state = normalize_step_state(state)
            if not stage or not state:
                continue
            raw_detail = item.get("detail")
            detail = dict(raw_detail) if isinstance(raw_detail, dict) else {"message": _safe_message(raw_detail)} if raw_detail else {}
            for key in ("step_id", "main_step_id", "evidence", "occurred_at", "started_at", "completed_at", "duration_ms", "message", "error_code", "route_attempt_no"):
                if item.get(key) is not None:
                    detail[key] = item[key]
            detail["event_time_known"] = bool(detail.get("occurred_at") or detail.get("captured_at") or detail.get("created_at") or (
                state in {"success", "failed", "skipped", "stopped"} and detail.get("completed_at")
            ))
            if state == "pending" and detail.get("evidence") == "unconfirmed":
                detail["event_time_known"] = item.get("event_time_known") is True
            result.append({"stage": stage, "event_type": "legacy.progress", "detail": {"step_state": state, **detail}, "message": item.get("message"), "legacy_index": index})
    if any(_event_detail(value).get("started_at") for value in result):
        result.sort(key=lambda value: (_time_value(_event_detail(value).get("started_at")) is None, _time_value(_event_detail(value).get("started_at")) or 0))
    return result


def _route_numbers(events: list[dict[str, Any]], run: dict[str, Any]) -> list[int]:
    values = {_event_route_attempt_no(event) for event in events}
    data = run.get("data") if isinstance(run.get("data"), dict) else {}
    for owner in (run, data):
        for key in ("route_attempt_no", "selected_route_attempt_no"):
            try:
                value = int(owner.get(key))
            except (TypeError, ValueError):
                value = 0
            if value > 0:
                values.add(value)
    return sorted(value for value in values if value is not None)


def _selected_route_attempt_no(events: list[dict[str, Any]], run: dict[str, Any]) -> int | None:
    data = run.get("data") if isinstance(run.get("data"), dict) else {}
    for owner in (run, data):
        for key in ("selected_route_attempt_no", "route_attempt_no"):
            try:
                value = int(owner.get(key))
            except (TypeError, ValueError):
                value = 0
            if value > 0:
                return value
    values = [value for value in (_event_route_attempt_no(event) for event in events) if value is not None]
    return max(values) if values else None


def _remote_boundary_step(task_type: str, event: dict[str, Any], steps: list[dict[str, Any]], attempts: list[dict[str, Any]]) -> str | None:
    """把公共远端边界事件关联到有结构化证据的实际业务阶段。"""
    detail = _event_detail(event)
    if task_type != "token_refresh" or _raw_stage(event) not in {"remote_request", "reconcile"}:
        return None
    if not str(event.get("event_type") or "").startswith("remote.") or detail.get("action") != "token_refresh":
        return None
    trigger = detail.get("trigger_stage")
    if trigger and _raw_to_main(task_type, normalize_stage(trigger), {}, steps) == "authenticate":
        return "authenticate"
    latest = next((value for value in reversed(attempts) if value.get("main_step_id") != "result"), {})
    if latest.get("main_step_id") == "authenticate" and any(
        value.get("main_step_id") == "authenticate" and value.get("state") == "running"
        and value.get("evidence") not in {"not_executed", "unobserved"}
        for value in attempts
    ):
        return "authenticate"
    return None


def _close_terminal_steps(
    steps: list[dict[str, Any]], *, task_type: str = "", run: dict[str, Any], attempts: list[dict[str, Any]],
    template_order: dict[str, int], recorded_steps: set[str], unmapped_activity: bool,
    remote_or_resource_observed: bool = False, task_lifecycle_observed: bool,
) -> None:
    """终态只关闭界面活动态，按真实执行位置分别收敛未执行与记录缺口。"""
    status = str(run.get("status") or "").lower()
    reconcile = status in {"attention_required", "request_unknown", "unknown", "manual_reconcile", "password_confirmation_pending"}
    closed = status in {"success", "partial_success", "failed", "stopped", "cancelled", "canceled", "interrupted", "deactivated", "unsupported"} or reconcile
    summary = run.get("result_summary") if isinstance(run.get("result_summary"), dict) else {}
    awaiting_steps = summary.get("awaiting_steps") or []
    observed_template_ids = {
        step_id for step_id in recorded_steps if step_id in template_order and step_id != "result"
    } | {
        item["id"] for item in steps
        if item["id"] in template_order and item["id"] != "result"
        and (item.get("started_at") or item.get("observed_order") is not None)
    }
    max_observed_template_pos = max((template_order[step_id] for step_id in observed_template_ids), default=-1)
    if not closed:
        if status == "waiting" and task_type == "account_completion" and awaiting_steps and max_observed_template_pos >= 0:
            for item in steps:
                step_id = item["id"]
                if step_id == "result":
                    continue
                position = template_order.get(step_id)
                if (
                    item.get("evidence") == "unobserved"
                    and not item.get("started_at")
                    and step_id not in recorded_steps
                    and position is not None
                    and position > max_observed_template_pos
                ):
                    _state(item, "pending" if item.get("state") != "skipped" else "skipped",
                           display="not_executed", reason="等待关联子任务完成后继续执行")
        return
    business_attempts = [value for value in attempts if value.get("main_step_id") != "result"]
    business_recorded = {value for value in recorded_steps if value != "result"}
    no_business_started = (
        not business_attempts
        and not business_recorded
        and not unmapped_activity
        and not remote_or_resource_observed
        and not task_lifecycle_observed
    )
    cancel_before_start = no_business_started and status in {"cancelled", "canceled", "stopped"}
    never_started = cancel_before_start or (
        no_business_started and "started_at" in run and run.get("started_at") is None
    )
    cancel_status = status in {"cancelled", "canceled", "stopped", "interrupted"}
    blocked_by: dict[str, dict[str, Any]] = {}
    if status not in {"success", "partial_success"} and business_attempts:
        failures = [
            value for value in _unrecovered_failures(attempts)
            if value.get("evidence") in {"explicit", "legacy"} and not value.get("child_task_id")
            and value.get("main_step_id") in template_order
        ]
        for value in failures:
            blocked_by[value["main_step_id"]] = {
                "step_id": value["main_step_id"],
                "label": value.get("label") or value.get("raw_stage"),
                "failed": True,
            }
        for item in steps:
            step_id = item["id"]
            if step_id == "result" or step_id not in template_order or step_id in blocked_by:
                continue
            execution = item.get("execution") or {}
            if item.get("state") == "failed":
                blocked_by[step_id] = {
                    "step_id": step_id,
                    "label": item.get("label") or step_id,
                    "failed": True,
                }
            elif item.get("state") == "running" or (item.get("state") == "pending" and item.get("evidence") == "unconfirmed"):
                blocked_by[step_id] = {
                    "step_id": step_id,
                    "label": item.get("label") or step_id,
                    "failed": False,
                }
            elif execution.get("kind") == "child_task" and execution.get("dependency_state") in {"blocked", "waiting"}:
                blocked_by[step_id] = {
                    "step_id": step_id,
                    "label": item.get("label") or step_id,
                    "failed": execution.get("dependency_state") == "blocked",
                }
        for _ in range(len(steps)):
            previous = len(blocked_by)
            for item in steps:
                if item["id"] in recorded_steps or item.get("started_at"):
                    continue
                blocker = next((blocked_by[key] for key in item.get("depends_on", []) if key in blocked_by), None)
                if blocker:
                    blocked_by[item["id"]] = blocker
            if len(blocked_by) == previous:
                break
    downstream_halted = (
        status not in {"success", "partial_success"}
        and bool(business_attempts)
        and not unmapped_activity
        and max_observed_template_pos >= 0
        and (
            cancel_status
            or any(template_order.get(step_id, -1) >= max_observed_template_pos for step_id in blocked_by)
        )
    )
    tail_blocker = max(
        (value for step_id, value in blocked_by.items() if step_id in observed_template_ids),
        key=lambda value: template_order.get(value["step_id"], -1),
        default=None,
    )
    unresolved_display = status if reconcile else "interrupted" if cancel_status else "unconfirmed"
    for item in steps:
        step_id = item["id"]
        if step_id == "result":
            continue
        position = template_order.get(step_id)
        item_start = _time_value(item.get("started_at"))
        first_sequence = next((value.get("sequence", 0) for value in attempts if value.get("main_step_id") == step_id), -1)
        started_later = position is not None and any(
            value.get("main_step_id") != "result"
            and template_order.get(value.get("main_step_id"), -1) > position
            and value.get("state") in {"running", "success", "failed"}
            and value.get("evidence") not in {"not_executed", "unobserved"}
            and (
                _time_value(value.get("created_at")) > item_start
                if item_start is not None and _time_value(value.get("created_at")) is not None
                else value.get("sequence", 0) > first_sequence
            )
            for value in attempts
        )
        unentered = step_id not in recorded_steps and not item.get("started_at")
        blocker = blocked_by.get(step_id)
        blocked = blocker is not None and unentered and status not in {"success", "partial_success"}
        awaiting_downstream = (
            status == "partial_success"
            and task_type == "account_completion"
            and bool(awaiting_steps)
            and item.get("evidence") == "unobserved"
            and unentered
            and position is not None
            and max_observed_template_pos >= 0
            and position > max_observed_template_pos
        )
        halted_downstream = (
            downstream_halted
            and item.get("evidence") == "unobserved"
            and unentered
            and position is not None
            and position > max_observed_template_pos
        )
        if item.get("evidence") == "not_executed" or never_started or awaiting_downstream or blocked or halted_downstream:
            if never_started:
                reason = "任务在开始执行前已取消" if cancel_before_start else "本次执行未开始"
            elif awaiting_downstream:
                reason = "等待关联子任务完成后继续执行"
            elif blocked:
                reason = f"因“{blocker['label']}”{'失败' if blocker.get('failed') else '未完成'}，未进入该阶段"
            elif halted_downstream:
                if tail_blocker is not None:
                    reason = f"因“{tail_blocker['label']}”{'失败' if tail_blocker.get('failed') else '未完成'}，未进入该阶段"
                elif cancel_status:
                    reason = "任务已停止，未进入该阶段"
                else:
                    reason = "前序阶段未完成，本次未执行该阶段"
            else:
                reason = item.get("reason") or item.get("message") or "本次未执行该阶段"
            _state(item, "pending" if item.get("state") != "skipped" else "skipped", display="not_executed", reason=reason)
        elif (
            step_id == "plan_check"
            and item.get("state") == "pending"
            and item.get("evidence") == "explicit"
            and "等待查询结果" in str(item.get("message") or "")
        ):
            _state(item, "pending", display="waiting", reason=item.get("message"))
        elif item.get("evidence") == "unobserved":
            _state(item, "pending", display="record_incomplete", reason="历史记录中缺少该阶段的执行证据")
        elif item.get("state") == "running" or (item.get("state") == "pending" and item.get("evidence") == "unconfirmed"):
            display = "record_incomplete" if started_later else unresolved_display
            reason = "后续阶段已有执行记录，但本阶段缺少结束事件" if started_later else "阶段已开始，但没有记录结束结果"
            _state(item, "pending", display=display, reason=reason)
            item["evidence"] = "unconfirmed"
        for child in item.get("children", []):
            if child.get("state") == "running" or (child.get("state") == "pending" and child.get("evidence") == "unconfirmed"):
                display = "record_incomplete" if started_later else unresolved_display
                _state(child, "pending", display=display, reason="子阶段已开始，但缺少结束事件")
                child["evidence"] = "unconfirmed"


def _project_step_instances(steps: list[dict[str, Any]], attempts: list[dict[str, Any]]) -> None:
    """把同一线路内的显式阶段实例作为追加证据保留。

    旧事件没有实例号时继续使用原有聚合逻辑；有实例号时，晚到的另一个
    实例只进入历史列表，不覆盖当前实例的定位信息。
    """
    by_step: dict[tuple[str, str | None], list[dict[str, Any]]] = {}
    for attempt in attempts:
        instance_id = attempt.get("step_instance_id")
        if not instance_id:
            continue
        key = (str(attempt.get("main_step_id") or ""), str(attempt.get("child_step_id")) if attempt.get("child_step_id") else None)
        by_step.setdefault(key, []).append(attempt)
        if attempt.get("child_step_id"):
            # 父步骤也保留实例索引，详情页无需先展开子步骤才能定位。
            by_step.setdefault((str(attempt.get("main_step_id") or ""), None), []).append(attempt)
    for item in steps:
        for key, target in [((item["id"], None), item), *[((item["id"], child["id"]), child) for child in item.get("children", [])]]:
            values = by_step.get(key) or []
            if not values:
                continue
            instances: list[dict[str, Any]] = []
            for attempt in values:
                instance_id = str(attempt["step_instance_id"])
                found = next((value for value in instances if value["step_instance_id"] == instance_id), None)
                if found is None:
                    found = {"step_instance_id": instance_id, "state": attempt.get("state"), "started_at": attempt.get("started_at") or (attempt.get("created_at") if attempt.get("state") not in {"success", "failed", "skipped", "stopped"} else None), "completed_at": None, "event_ids": []}
                    instances.append(found)
                terminal_states = {"success", "failed", "skipped", "stopped"}
                attempt_state = attempt.get("state") or found.get("state")
                # 同一实例已经有终态后，迟到 running 仍保留事件编号供审计，
                # 但不能清空完成时间或把主卡片退回运行中。
                late_terminal_running = attempt_state == "running" and found.get("state") in terminal_states
                if late_terminal_running:
                    attempt["late_terminal_running"] = True
                if not late_terminal_running:
                    found["state"] = attempt_state
                observed_start = attempt.get("started_at") or (attempt.get("created_at") if attempt_state not in terminal_states else None)
                if observed_start and not found.get("started_at"):
                    found["started_at"] = observed_start
                if attempt_state == "running" and not late_terminal_running:
                    found["completed_at"] = None
                elif attempt_state in terminal_states:
                    found["completed_at"] = attempt.get("completed_at") or attempt.get("created_at")
                if not late_terminal_running and found.get("started_at") and found.get("completed_at"):
                    start = _time_value(found["started_at"])
                    end = _time_value(found["completed_at"])
                    if start is not None and end is not None and end > start:
                        found["duration_ms"] = max(0, int((end - start) * 1000))
                _append_unique(found["event_ids"], attempt.get("event_id"))
                if not late_terminal_running:
                    for key_name in ("duration_ms", "error_code", "message"):
                        if key_name == "duration_ms" and attempt_state in terminal_states and not found.get("started_at"):
                            found["duration_ms"] = None
                        elif attempt.get(key_name) is not None:
                            found[key_name] = attempt[key_name]
            target["step_instances"] = instances


def _latest_instance_id(target: dict[str, Any]) -> str | None:
    """返回当前步骤实例；历史实例只用于详情审计。"""
    values = target.get("step_instances") or []
    if not values:
        return None
    ranked = list(enumerate(values))
    ranked.sort(key=lambda pair: (_time_value(pair[1].get("started_at")) is None,
                                 _time_value(pair[1].get("started_at")) or 0,
                                 pair[0]))
    return str(ranked[-1][1].get("step_instance_id"))


def _project_current_instances(steps: list[dict[str, Any]]) -> dict[tuple[str, str | None], str]:
    """让主卡片使用当前实例，保留旧实例供历史定位。"""
    selected: dict[tuple[str, str | None], str] = {}
    for item in steps:
        children = item.get("children") or []
        if children:
            for child in children:
                instance_id = _latest_instance_id(child)
                if instance_id:
                    selected[(item["id"], child["id"])] = instance_id
                    current = next((value for value in child["step_instances"]
                                    if str(value.get("step_instance_id")) == instance_id), None)
                    if current:
                        for key in ("state", "started_at", "completed_at", "duration_ms", "message"):
                            child[key] = current.get(key)
                        child["active"] = child.get("state") == "running"
                        child["display_status"] = child.get("state") or "pending"
            current_children = [child for child in children if (item["id"], child["id"]) in selected]
            if current_children:
                starts = [_time_value(child.get("started_at")) for child in current_children]
                ends = [_time_value(child.get("completed_at")) for child in current_children]
                item["started_at"] = min(
                    (child.get("started_at") for child in current_children if child.get("started_at")),
                    key=lambda value: _time_value(value) if _time_value(value) is not None else float("inf"),
                    default=None,
                )
                if any(child.get("state") == "running" for child in current_children):
                    state = "running"
                elif any(child.get("state") == "failed" for child in current_children):
                    state = "failed"
                elif all(child.get("state") in {"success", "skipped"} for child in current_children):
                    state = "success"
                else:
                    state = next((child.get("state") for child in current_children if child.get("state")), "pending")
                _state(item, state)
                if state != "running" and all(value is not None for value in ends):
                    item["completed_at"] = max(
                        (child.get("completed_at") for child in current_children if child.get("completed_at")),
                        key=lambda value: _time_value(value) if _time_value(value) is not None else float("-inf"),
                        default=None,
                    )
                else:
                    item["completed_at"] = None
                start, end = _time_value(item.get("started_at")), _time_value(item.get("completed_at"))
                item["duration_ms"] = max(0, int((end - start) * 1000)) if start is not None and end is not None and end > start else None
                latest_child = max(current_children, key=lambda child: _time_value(child.get("started_at")) or 0)
                item["message"] = latest_child.get("message")
                item["last_event_id"] = latest_child.get("last_event_id")
        else:
            instance_id = _latest_instance_id(item)
            if not instance_id:
                continue
            selected[(item["id"], None)] = instance_id
            current = next((value for value in item["step_instances"]
                            if str(value.get("step_instance_id")) == instance_id), None)
            if not current:
                continue
            for key in ("state", "started_at", "completed_at", "duration_ms", "message"):
                item[key] = current.get(key)
            if current.get("state") == "running":
                item["completed_at"] = None
            item["active"] = item.get("state") == "running"
            item["display_status"] = item.get("state") or "pending"
    return selected


def _attempts_for_current_instances(
    attempts: list[dict[str, Any]], selected: dict[tuple[str, str | None], str],
) -> list[dict[str, Any]]:
    """过滤历史实例和终态后的审计回调，避免覆盖当前卡片。"""
    result = []
    for attempt in attempts:
        if attempt.get("late_terminal_running"):
            continue
        instance_id = attempt.get("step_instance_id")
        if instance_id:
            key = (str(attempt.get("main_step_id") or ""),
                   str(attempt.get("child_step_id")) if attempt.get("child_step_id") else None)
            if selected.get(key) != str(instance_id):
                continue
        result.append(attempt)
    return result


def _authentication_confirmations(attempts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """只接受当前认证边界之后的实际完成回执，迟到事件按真实时钟比较。"""
    actual = [value for value in attempts if value.get("evidence") in {"explicit", "legacy"}]
    entered = [value for value in actual if value.get("main_step_id") == "authenticate"
               and value.get("state") in {"running", "success", "failed"}]

    def not_before(value: dict[str, Any], boundary: dict[str, Any]) -> bool:
        value_time = _time_value(value.get("created_at") or value.get("completed_at") or value.get("started_at"))
        boundary_time = _time_value(boundary.get("created_at") or boundary.get("completed_at") or boundary.get("started_at"))
        if value_time is not None and boundary_time is not None:
            return value_time >= boundary_time
        return value.get("sequence", -1) >= boundary.get("sequence", -1)

    return [value for value in actual if (
        value.get("main_step_id") == "authenticate" and (
            value.get("raw_stage") == "email_otp" and value.get("state") in {"success", "skipped"}
            or value.get("raw_stage") == "authenticate" and value.get("state") == "success"
        ) or value.get("main_step_id") == "token" and value.get("state") == "success"
    ) and all(not_before(value, boundary) for boundary in entered)]


def _project_registration_authentication(
    steps: list[dict[str, Any]], task_type: str, attempts: list[dict[str, Any]],
) -> None:
    """注册认证按全部已观察子阶段聚合，准备完成不能代替身份验证完成。"""
    if task_type not in {"registration", "registration_resume"}:
        return
    item = _find_step(steps, "authenticate")
    if not item:
        return
    children = item.get("children") or []
    if not children:
        confirmation = next((value for value in _authentication_confirmations(attempts)
                             if value.get("main_step_id") == "token"), None)
        if confirmation and item.get("state") != "failed" and item.get("evidence") != "unobserved":
            _state(item, "success")
            item["reason"] = "已取得登录会话，身份验证已确认"
        return
    children.sort(key=lambda child: (
        _time_value(child.get("started_at")) is None,
        _time_value(child.get("started_at")) or 0,
        child.get("observed_order") if child.get("observed_order") is not None else float("inf"),
    ))
    observed = [child for child in children if child.get("evidence") not in {"unobserved", "not_executed"}]
    if not observed:
        return
    item["started_at"] = min(
        (child["started_at"] for child in observed if child.get("started_at")),
        key=lambda value: _time_value(value) if _time_value(value) is not None else float("inf"),
        default=None,
    )
    latest = next((value for value in reversed(attempts) if value.get("main_step_id") == "authenticate"
                   and value.get("state") != "pending" and value.get("evidence") != "unconfirmed"), None)
    if latest:
        item["message"] = latest.get("message")
        item["last_event_id"] = latest.get("event_id")
    # 完整子阶段优先保留最早认证收口；内部记录缺失时只有明确会话回执确认业务完成。
    eligible = _authentication_confirmations(attempts)
    confirmation = (next((value for value in eligible if value.get("main_step_id") == "token"), None)
                    if any(child.get("state") not in {"success", "skipped"} for child in observed) else None)
    confirmation = confirmation or next(iter(eligible), None)
    confirmation_is_current = confirmation is not None
    if any(child.get("state") == "failed" for child in observed):
        state = "failed"
    elif confirmation_is_current and confirmation.get("main_step_id") == "token":
        # 同 Run、同线路、当前实例的明确会话回执确认业务完成；子阶段原记录仍保留缺口。
        state = "success"
    elif any(child.get("state") == "running" for child in observed):
        state = "running"
    elif all(child.get("state") in {"success", "skipped"} for child in observed):
        state = "success" if confirmation_is_current else "running"
    else:
        state = "pending"
    _state(item, state)
    if state == "pending" and any(child.get("evidence") == "unconfirmed" for child in observed):
        # 其他子阶段的明确记录不能覆盖尚未确认的认证结果。
        item["evidence"] = "unconfirmed"
    if state == "running" and all(child.get("state") in {"success", "skipped"} for child in observed):
        item["reason"] = "已完成当前准备阶段，等待身份验证结果"
    elif state == "success" and confirmation and confirmation.get("main_step_id") == "token":
        item["reason"] = "已取得登录会话，身份验证已确认"
    else:
        item["reason"] = None
    ends = [child.get("completed_at") for child in observed]
    if state == "success" and confirmation:
        ends.append(confirmation.get("completed_at") or confirmation.get("created_at"))
    item["completed_at"] = max(
        (value for value in ends if value), key=lambda value: _time_value(value) or 0, default=None,
    ) if state in {"success", "failed"} and all(ends) else None
    start, end = _time_value(item.get("started_at")), _time_value(item.get("completed_at"))
    item["duration_ms"] = max(0, int((end - start) * 1000)) if start is not None and end is not None else None


def _project_record_integrity(steps: list[dict[str, Any]], run: dict[str, Any]) -> None:
    """业务完成与诊断记录完整性分别投影，绝不补写子阶段状态和时钟。"""
    closed = str(run.get("status") or "").lower() not in _ACTIVE_PROGRESS_STATUSES | {"", "queued", "pending"}

    def project(node: dict[str, Any], *, business_closed: bool = False, child: bool = False) -> list[dict[str, str]]:
        gaps: list[dict[str, str]] = []
        node_closed = closed or business_closed or node.get("state") in {"success", "failed", "skipped"}
        for nested in node.get("children", []):
            gaps.extend(project(nested, business_closed=node_closed, child=True))
        observed = [value for value in node.get("attempts", [])
                    if value.get("evidence") not in {"not_executed", "unobserved"} and not value.get("late_terminal_running")]
        latest_records: dict[tuple[str, str], dict[str, Any]] = {}
        for value in observed:
            if node.get("children") and value.get("step_id"):
                continue
            latest_records[(str(value.get("raw_stage") or ""), str(value.get("step_instance_id") or ""))] = value
        open_record = any(value.get("state") == "running" or value.get("evidence") == "unconfirmed"
                          for value in latest_records.values())
        unfinished = (node.get("state") in {"running", "pending"} and bool(observed)) or open_record
        unconfirmed = node.get("evidence") == "unconfirmed" or node.get("display_status") == "record_incomplete" and bool(observed)
        receipt_only = bool(observed) and all(value.get("evidence") == "summary_receipt" for value in observed)
        if not gaps and ((node_closed and unfinished) or unconfirmed or receipt_only):
            reason = "业务回执已保存，但缺少实际阶段起止记录" if receipt_only else (
                "子阶段已开始，但缺少结束事件" if child else "阶段已开始，但没有记录结束结果"
            )
            gaps.append({"step_id": node["id"], "reason": reason})
        if node.get("state") in {"success", "failed", "stopped"} and not node.get("started_at") and not receipt_only and not gaps:
            outcome = "完成" if node["state"] == "success" else "结束"
            gaps.append({"step_id": node["id"], "reason": f"已记录{outcome}结果，但缺少阶段开始记录或开始时间"})
        # 已完成的主步骤不能把内部未结束阶段展示为仍在执行，也不据此写入完成时刻。
        if child and business_closed and node.get("state") == "running":
            _state(node, "pending", display="record_incomplete", reason="子阶段已开始，但缺少结束事件")
            node["evidence"] = "unconfirmed"
        # 旧实例未收口仍属于记录缺口；新的成功实例不会覆盖它的原始状态。
        child_instances = {value.get("step_instance_id") for nested in node.get("children", []) for value in nested.get("step_instances", [])}
        for instance in node.get("step_instances", []):
            if instance.get("step_instance_id") in child_instances:
                continue
            if node_closed and instance.get("state") == "running" and not any(value["step_id"] == node["id"] for value in gaps):
                gaps.append({"step_id": node["id"], "reason": "历史阶段实例已开始，但缺少结束事件"})
        node["record_gaps"] = list({(value["step_id"], value["reason"]): value for value in gaps}.values())
        node["record_status"] = "gaps" if gaps else "complete" if (
            (observed and node.get("state") in {"success", "failed", "skipped"})
            or node.get("evidence") in {"config_snapshot", "result_summary_not_entered"}
        ) else "unknown"
        return node["record_gaps"]

    for item in steps:
        project(item)


def _skip_local_inspection_branches(steps: list[dict[str, Any]], task_type: str, run: dict[str, Any]) -> None:
    """本地巡检回执明确未进入网络时，保留具体跳过原因和未知时钟。"""
    if task_type != "account_inspection":
        return
    summary = run.get("result_summary") if isinstance(run.get("result_summary"), dict) else {}
    reason = {
        "valid": "AT 本地有效，无需网络请求",
        "deleted_skipped": "账号已删除，本次未进入网络巡检",
        "deactivated_skipped": "账号已标记为已废，本次未进入网络巡检",
    }.get(summary.get("inspection_outcome"))
    if not reason:
        return
    for item in steps:
        if item["id"] in {"network", "authenticate", "token", "plan_check"} and not item.get("attempts"):
            _state(item, "skipped", reason=reason)
            item["evidence"] = "result_summary_not_entered"


def _project_debug_pause(steps: list[dict[str, Any]], run: dict[str, Any], current: dict[str, Any] | None) -> dict[str, Any] | None:
    """调试保留只改变展示和计时，不改变运行与阶段事实。"""
    source = run.get("debug_pause")
    if str(run.get("status") or "") not in _ACTIVE_PROGRESS_STATUSES or not isinstance(source, dict) or source.get("state") != "paused":
        return None
    pause = {"state": "paused", **{
        key: source.get(key) if _time_value(source.get(key)) is not None else None
        for key in ("paused_at", "hold_until")
    }}
    if current:
        parent = _find_step(steps, current["step_id"])
        if parent is not None:
            child = next((item for item in parent.get("children", []) if item["id"] == current.get("child_step_id")), None)
            for item in (parent, child):
                if item is not None and item.get("state") == "running" and not item.get("completed_at"):
                    item["display_status"] = "debug_paused"
                    item["debug_pause"] = dict(pause)
    return pause


def _correct_historical_mfa_events(task_type: str, run: dict[str, Any], events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """仅在明确诊断为 MFA 失败时纠正旧版错误阶段投影。"""
    if task_type not in {"token_refresh", "live_check"} or str(run.get("status") or "") in _ACTIVE_PROGRESS_STATUSES | {"success"}:
        return events
    summary = run.get("result_summary") if isinstance(run.get("result_summary"), dict) else {}
    diagnostics = summary.get("auth_diagnostics") if isinstance(summary.get("auth_diagnostics"), dict) else {}
    operation = diagnostics.get("operation")
    if operation == "password_email_fallback":
        operation = diagnostics.get("cause_operation")
    if operation not in {"mfa_issue_challenge", "mfa_verify"}:
        return events
    if any(_raw_stage(event) == "mfa_challenge" and _event_state(event) == "failed" for event in events):
        return events
    matches = [index for index, event in enumerate(events)
               if _event_state(event) == "failed" and (
                   (_raw_stage(event) == "login_password" and event.get("message") == "Protocol v2 密码认证未完成")
                   or (_raw_stage(event) == "email_otp" and event.get("message") == "邮箱验证码未完成")
               )]
    if not matches:
        return events
    matched = matches[-1]
    method = str(_event_detail(events[matched]).get("auth_method") or "")
    prior_false_password = None
    if method and _raw_stage(events[matched]) == "email_otp":
        for index in range(matched - 1, -1, -1):
            event = events[index]
            state = _event_state(event)
            if state in {"running", "success"}:
                break
            if index in matches and _raw_stage(event) == "login_password" and _event_detail(event).get("auth_method") == method:
                prior_false_password = index
                break
            if state == "failed":
                break
    group_start = prior_false_password if prior_false_password is not None else matched
    stale_skip = next((index for index, event in enumerate(events) if index > group_start
                       and _raw_stage(event) == "mfa_challenge" and _event_state(event) == "skipped"
                       and (not method or not _event_detail(event).get("auth_method") or _event_detail(event).get("auth_method") == method)
                       and event.get("message") == "本次认证未进入 TOTP MFA"), None)
    corrected = []
    for index, event in enumerate(events):
        if index in {stale_skip, prior_false_password}:
            continue
        if index == matched:
            detail = dict(_event_detail(event))
            detail["original_reported_stage"] = _original_stage(event)
            detail["raw_stage"] = "mfa_challenge"
            detail["auth_diagnostics"] = diagnostics
            event = {**event, "stage": "mfa_challenge", "message": "MFA 验证未完成（历史阶段标记已纠正）", "detail": detail}
        corrected.append(event)
    return corrected


_PLAN_INLINE_REFRESH_STAGES = frozenset({
    "preflight", "network", "authenticate", "browser", "page", "login",
    "login_password", "login_mfa", "email_otp", "mfa_challenge", "token",
    "nested_live_check", "remote_request", "reconcile",
})
_EXTRACT_INLINE_LIVENESS_STAGES = frozenset({
    "network", "authenticate", "browser", "page", "login", "login_password",
    "login_mfa", "email_otp", "mfa_challenge", "token", "nested_live_check",
})
_EXTRACT_REFRESH_AUTH_STAGES = frozenset({
    "authenticate", "browser", "page", "login", "login_password",
    "login_mfa", "email_otp", "mfa_challenge", "token",
})


def _normalize_inline_liveness_events(task_key: str, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """把历史内联查活/刷新事件归入对应父步骤，避免污染主流程或生成未知卡片。"""
    has_explicit_events = any("legacy_index" not in event and _event_state(event) is not None for event in events)
    if task_key == "plan_check":
        has_inline_refresh = any(
            (_raw_stage(event) == "refresh_token" or _event_detail(event).get("main_step_id") == "refresh_token")
            and "legacy_index" not in event
            for event in events
        )
        refresh_failed = any(
            (_raw_stage(event) == "refresh_token" or _event_detail(event).get("main_step_id") == "refresh_token")
            and _event_state(event) == "failed"
            for event in events
        )
        plan_started = any(
            "legacy_index" not in event
            and _raw_stage(event) == "plan_check"
            and (
                _event_state(event) in {"running", "success"}
                or event.get("event_type") == "promotion.query.recorded"
            )
            for event in events
        ) or (
            not has_explicit_events
            and any(_raw_stage(event) == "plan_check" and _event_state(event) in {"running", "success"} for event in events)
        )
        explicit_outer_network = False
        scan_refresh_open = False
        for event in events:
            if "legacy_index" in event:
                continue
            raw = _raw_stage(event)
            state = _event_state(event)
            detail = _event_detail(event)
            explicit_main = str(detail.get("main_step_id") or detail.get("step_id") or "").strip()
            if raw == "refresh_token" and explicit_main in {"", "refresh_token"} and not detail.get("child_step_id"):
                if state == "running":
                    scan_refresh_open = True
                elif state in {"success", "failed", "skipped"}:
                    scan_refresh_open = False
                continue
            if raw == "network" and not scan_refresh_open and explicit_main in {"", "network"} and state is not None:
                explicit_outer_network = True
        refresh_open = False
        normalized: list[dict[str, Any]] = []
        for event in events:
            raw = _raw_stage(event)
            state = _event_state(event)
            detail = _event_detail(event)
            explicit_main = str(detail.get("main_step_id") or detail.get("step_id") or "").strip()
            if "legacy_index" in event and has_explicit_events:
                if refresh_failed and not plan_started and raw == "plan_check":
                    continue
                if has_inline_refresh and raw in _PLAN_INLINE_REFRESH_STAGES and raw != "preflight" and not (
                    raw == "network" and explicit_outer_network
                ):
                    continue
            if raw == "refresh_token" and explicit_main in {"", "refresh_token"} and not detail.get("child_step_id"):
                if state == "running":
                    refresh_open = True
                elif state in {"success", "failed", "skipped"}:
                    refresh_open = False
                normalized.append(event)
                continue
            if refresh_failed and not plan_started and raw == "plan_check" and not explicit_main and state in {"failed", None}:
                # 预刷新失败后未发起任何套餐请求时，忽略历史兜底写入的 0ms plan_check 失败事件。
                continue
            if refresh_open and not explicit_main and raw in _PLAN_INLINE_REFRESH_STAGES:
                next_detail = dict(detail)
                next_detail["main_step_id"] = "refresh_token"
                if state is not None and not next_detail.get("child_step_id") and not next_detail.get("child_id"):
                    next_detail["child_step_id"] = "session_token" if raw == "token" else raw
                normalized.append({**event, "detail": next_detail})
                continue
            normalized.append(event)
        return normalized

    if task_key == "extract_link":
        # 提链自身的预检事件表示外层阶段有独立收口，不能由内联查活开始推成成功。
        owns_preflight = any(event.get("event_type") == "extract.preflight" for event in events)
        has_refresh = any(
            _raw_stage(event) == "refresh_token"
            or _event_detail(event).get("main_step_id") == "refresh_token"
            or _raw_stage(event) in _EXTRACT_REFRESH_AUTH_STAGES
            for event in events
        )
        inline_token_failed = any(
            "legacy_index" not in event
            and _event_state(event) == "failed"
            and (
                _raw_stage(event) in (_EXTRACT_REFRESH_AUTH_STAGES | {"access_token", "refresh_token"})
                or _event_detail(event).get("main_step_id") in {"access_token", "refresh_token"}
            )
            for event in events
        )
        refresh_phase = False
        extraction_started = False
        outer_preflight_open = False
        outer_preflight_closed = False
        normalized = []

        def close_outer_preflight(anchor: dict[str, Any]) -> None:
            nonlocal outer_preflight_closed
            if owns_preflight or not outer_preflight_open or outer_preflight_closed:
                return
            outer_preflight_closed = True
            ts = _event_time(anchor)
            close_detail: dict[str, Any] = {"step_state": "success", "raw_stage": "preflight"}
            if ts:
                close_detail["completed_at"] = ts
            normalized.append({
                "id": None,
                "run_id": _event_run_id(anchor),
                "stage": "preflight",
                "event_type": "stage.success",
                "created_at": ts,
                "message": "提链前置配置检查通过",
                "detail": close_detail,
            })

        for event in events:
            raw = _raw_stage(event)
            state = _event_state(event)
            detail = _event_detail(event)
            explicit_main = str(detail.get("main_step_id") or detail.get("step_id") or "").strip()
            if "legacy_index" in event and has_explicit_events and raw in (_EXTRACT_INLINE_LIVENESS_STAGES | {"preflight"}):
                continue
            if raw in {"extract_link", "extraction"}:
                close_outer_preflight(event)
                extraction_started = True
                normalized.append(event)
                continue
            if extraction_started or explicit_main:
                normalized.append(event)
                continue
            if raw == "refresh_token" or raw in _EXTRACT_REFRESH_AUTH_STAGES:
                close_outer_preflight(event)
                refresh_phase = True
            if raw == "access_token":
                close_outer_preflight(event)
                normalized.append(event)
                if state in {"failed", "success", "skipped"} and has_refresh:
                    refresh_phase = True
                continue
            if raw == "preflight":
                msg = str(event.get("message") or "")
                is_inline_preflight = (
                    "force_refresh" in detail
                    or "live_check_driver" in detail
                    or "protocol_version" in detail
                    or msg.startswith(("开始验证账号", "开始刷新账号", "查活配置预检"))
                )
                if is_inline_preflight:
                    close_outer_preflight(event)
                    target_main = "refresh_token" if refresh_phase else "access_token"
                    next_detail = dict(detail)
                    next_detail["main_step_id"] = target_main
                    if state is not None and not next_detail.get("child_step_id") and not next_detail.get("child_id"):
                        next_detail["child_step_id"] = "preflight"
                    normalized.append({**event, "detail": next_detail})
                    continue
                if state == "failed" and inline_token_failed and not owns_preflight:
                    close_outer_preflight(event)
                    target_main = "refresh_token" if (refresh_phase or has_refresh) else "access_token"
                    next_detail = dict(detail)
                    next_detail["main_step_id"] = target_main
                    next_detail["raw_stage"] = target_main
                    normalized.append({**event, "stage": target_main, "detail": next_detail})
                    continue
                if state == "running":
                    outer_preflight_open = True
                elif state in {"success", "failed", "skipped"}:
                    outer_preflight_closed = True
                normalized.append(event)
                continue
            if raw in _EXTRACT_INLINE_LIVENESS_STAGES:
                close_outer_preflight(event)
                target_main = "refresh_token" if (refresh_phase or raw in _EXTRACT_REFRESH_AUTH_STAGES) else "access_token"
                next_detail = dict(detail)
                next_detail["main_step_id"] = target_main
                if state is not None and not next_detail.get("child_step_id") and not next_detail.get("child_id"):
                    next_detail["child_step_id"] = "session_token" if raw == "token" else raw
                normalized.append({**event, "detail": next_detail})
                continue
            normalized.append(event)
        return normalized

    if task_key == "token_refresh":
        auth_failed = any(
            _raw_stage(event) in {"authenticate", "browser", "page", "login", "login_password", "login_mfa", "email_otp", "mfa_challenge"}
            and _event_state(event) == "failed"
            for event in events
        )
        refresh_entered = any(_raw_stage(event) == "refresh_token" and _event_state(event) is not None for event in events)
        token_started = any(_raw_stage(event) == "token" and _event_state(event) in {"running", "success"} for event in events)
        if auth_failed and not refresh_entered and not token_started:
            return [
                event for event in events
                if not (
                    _raw_stage(event) == "token"
                    and _event_state(event) == "failed"
                    and ("未取得并保存有效 AT" in str(event.get("message") or "") or "legacy_index" in event)
                )
            ]

    return events


def _synthesize_c2a_note_events(task_key: str, run: dict[str, Any], events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """旧 C2A 说明事件只证明进入该阶段，后续说明与 Run 终态不能补造结束。"""
    if task_key not in {"c2a_scan", "c2a_session_reimport"} or any(_event_state(event) is not None for event in events):
        return events
    known = {item["id"] for item in flow_for(task_key)} - {"result"}
    return [
        {**event, "detail": {**_event_detail(event), "step_state": "running", "evidence": "legacy"}}
        if str(event.get("event_type") or "").startswith("note.") and _raw_stage(event) in known else event
        for event in events
    ]


_SUMMARY_FALLBACK_TASKS = frozenset({
    "sub2api_scan", "sub2api_sync", "sub2api_manual_upload",
    "bulk_terminate", "task_terminate_bulk", "bulk_mutation",
    "sentinel_maintenance_check", "account_inspection_batch",
})


def _synthesize_summary_only_events(task_key: str, run: dict[str, Any], events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """明确业务摘要可确认对应结果，不能凭 Run 终态制造阶段或起止时钟。"""
    if task_key not in _SUMMARY_FALLBACK_TASKS or any(_event_state(event) is not None for event in events):
        return events
    status = str(run.get("status") or "").lower()
    summary = run.get("result_summary") if isinstance(run.get("result_summary"), dict) else {}
    if not summary or status not in {"success", "partial_success", "failed"}:
        return events
    synthesized: list[dict[str, Any]] = []

    def emit(stage_name: str, state_name: str) -> None:
        detail: dict[str, Any] = {"step_state": state_name, "evidence": "summary_receipt", "event_time_known": False}
        if summary.get("error_code"):
            detail["error_code"] = summary["error_code"]
        if status == "partial_success":
            detail["partial_success"] = True
        synthesized.append({"stage": stage_name, "event_type": "summary.receipt", "detail": detail,
                            "message": _safe_message(run.get("error_message") if state_name == "failed" else run.get("message"))})

    terminal = "failed" if status == "failed" else "success"
    if task_key in {"bulk_terminate", "task_terminate_bulk", "bulk_mutation"}:
        if any(key in summary for key in ("updated_count", "failed_count", "changed_count", "counts", "chunk_count")):
            emit("bulk_mutation" if task_key == "bulk_mutation" else "bulk_terminate", terminal)
    elif task_key == "sub2api_scan":
        if status == "failed" and summary.get("enabled") is False:
            emit("preflight", "failed")
        else:
            reasons = summary.get("reasons") or {}
            reason_codes = set(reasons) if isinstance(reasons, dict) else {
                str(value.get("code") or "") for value in reasons if isinstance(value, dict)
            } if isinstance(reasons, list) else set()
            scan_failed = bool(reason_codes.intersection({"backend_not_configured", "local_state_unavailable", "remote_scan_failed"}))
            scan_failed = scan_failed or summary.get("failure_stage") == "sub2api_scan" or summary.get("stage") == "sub2api_scan"
            if status == "failed" and scan_failed:
                emit("sub2api_scan", "failed")
            elif "processed" in summary and status in {"success", "partial_success"}:
                emit("sub2api_scan", "success")
                emit("sub2api_repair", "success")
    elif task_key in {"sub2api_sync", "sub2api_manual_upload"}:
        if status == "failed" and summary.get("error_code") in {"sub2api_disabled", "sub2api_not_configured"}:
            emit("preflight", "failed")
        elif summary.get("superseded") is True:
            emit("sub2api_sync", "skipped")
        elif any(key in summary for key in ("sub2api_account_id", "remote_account_id", "uploaded", "upload_confirmed", "local_confirmation")):
            emit("sub2api_sync", terminal)
    elif task_key == "sentinel_maintenance_check" and summary.get("last_status") in {"refreshed", "cached", "failed", "stale", "missing", "corrupt"}:
        emit("sentinel_check", terminal)
    # 批量巡检父任务的聚合计数只描述子任务；不冒充分派步骤执行记录。
    return [*events, *synthesized]


def _carry_forward_registration_route_events(
    task_key: str,
    selected_route: int,
    run_events: list[dict[str, Any]],
    selected_events: list[dict[str, Any]],
    steps: list[dict[str, Any]],
    step_resolutions: dict[tuple[str, str], str | None],
) -> list[dict[str, Any]]:
    """多线路注册在同一次 Run 内复用前序线路已完成的邮箱与浏览器事件。"""
    if task_key not in {"registration", "registration_resume"}:
        return selected_events
    prior_events = [
        event for event in run_events
        if (_event_route_attempt_no(event) or 0) > 0 and (_event_route_attempt_no(event) or 0) < selected_route
    ]
    if not prior_events:
        return selected_events
    selected_stage_steps = {
        _raw_to_main(task_key, _raw_stage(event), _event_detail(event), steps, step_resolutions)
        for event in selected_events
        if _event_state(event) is not None
    }
    candidates = ["email"]
    if "authenticate" in selected_stage_steps and _find_step(steps, "browser") is not None:
        candidates.append("browser")
    carried: list[dict[str, Any]] = []
    for target_step in candidates:
        if target_step in selected_stage_steps or _find_step(steps, target_step) is None:
            continue
        by_route: dict[int, list[dict[str, Any]]] = {}
        for event in prior_events:
            state = _event_state(event)
            if state is None:
                continue
            resolved = _raw_to_main(task_key, _raw_stage(event), _event_detail(event), steps, step_resolutions)
            if resolved == target_step:
                by_route.setdefault(int(_event_route_attempt_no(event)), []).append(event)
        for route_no in sorted(by_route, reverse=True):
            route_step_events = by_route[route_no]
            if _event_state(route_step_events[-1]) == "success":
                carried.extend(
                    event for event in route_step_events
                    if _event_state(event) in {"running", "success"}
                )
                break
    return [*carried, *selected_events] if carried else selected_events


def _strip_private_keys(steps: Iterable[dict[str, Any]]) -> None:
    for item in steps:
        for key in [name for name in item if name.startswith("_")]:
            item.pop(key, None)
        for child in item.get("children") or []:
            for key in [name for name in child if name.startswith("_")]:
                child.pop(key, None)


def _plan_country_failures(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按当前 Run 的最后一次逐国回执投影固定错误分类。"""
    from core.accounts.plans.errors import country_failures_from_events

    return country_failures_from_events([
        {**event, "stage": _raw_stage(event), "detail": _event_detail(event), "event_id": _event_id(event)}
        for event in events
    ])


def build_progress_snapshot(
    task_id: int,
    run_id: int,
    task_type: str,
    run: dict[str, Any] | None,
    events: Iterable[dict[str, Any]] | None,
    *,
    _include_routes: bool = True,
    _step_resolutions: dict[tuple[str, str], str | None] | None = None,
) -> dict[str, Any]:
    """构建安全的 v2 快照，同时保留 raw stage 证据。"""
    run_value = dict(run or {})
    task_key = str(task_type or "").strip().lower()
    step_resolutions = {} if _step_resolutions is None else _step_resolutions
    steps = _template(task_key, run_value)
    # 计划过滤不能丢掉真实的子任务引用；只补回已经有引用的稳定阶段。
    if task_key == "account_completion":
        for child in _child_tasks(run_value.get("result_summary") or {}):
            dispatch_id = _child_dispatch_step(child.get("task_type"))
            if dispatch_id and not _find_step(steps, dispatch_id):
                definition = next((value for value in flow_for(task_key) if value["id"] == dispatch_id), None)
                if definition:
                    steps.insert(max(0, len(steps) - 1), _step(definition))
    template_order = {item["id"]: index for index, item in enumerate(steps)}
    by_id = {item["id"]: item for item in steps}
    observations: dict[str, list[dict[str, Any]]] = {}
    activity: list[dict[str, Any]] = []
    attempts: list[dict[str, Any]] = []
    task_lifecycle: dict[str, dict[str, Any]] = {}
    explicit = False
    order = 0
    source_events = [
        dict(value) for value in (events or [])
        if isinstance(value, dict) and value.get("event_type") != DIAGNOSTIC_OBSERVATION_EVENT_TYPE
    ]
    # 只有完全没有 Run 标识的旧单次任务可以继续兼容；一旦同一输入中
    # 出现明确 Run，未标识事件就无法安全归属，必须单独展示为历史未知。
    explicit_run_ids = {_event_run_id(value) for value in source_events if _event_run_id(value) is not None}
    # 这些兼容事件来自当前 Run 自身的快照，不改变外部旧事件的归属判据。
    source_events.extend({**value, "run_id": run_id} for value in _legacy_events(run_value))
    current_run = str(run_id)
    unknown_events: list[dict[str, Any]] = []
    run_filtered: list[dict[str, Any]] = []
    for value in source_events:
        event_run = _event_run_id(value)
        if event_run == current_run or (event_run is None and not explicit_run_ids):
            run_filtered.append(value)
        elif event_run is None and explicit_run_ids:
            unknown_events.append({**value, "unknown_reason": "事件缺少 Run 归属"})
    # 已知其他 Run 的事件是历史事实，但不属于当前快照；不把它们伪装成
    # 当前线路，也不从它们推断成功或失败。
    source_events = run_filtered
    all_run_events = list(source_events)
    route_numbers = _route_numbers(source_events, run_value)
    selected_route = _selected_route_attempt_no(source_events, run_value)
    explicit_routes = {_event_route_attempt_no(value) for value in source_events if _event_route_attempt_no(value) is not None}
    if selected_route is not None:
        filtered_routes: list[dict[str, Any]] = []
        for value in source_events:
            route_no = _event_route_attempt_no(value)
            if route_no == selected_route or (route_no is None and (_event_is_job_level(value) or is_task_lifecycle_stage(task_key, _raw_stage(value)) or (not explicit_routes and selected_route is None))):
                filtered_routes.append(value)
            elif route_no is None:
                unknown_events.append({**value, "unknown_reason": "事件缺少线路归属"})
            # 其他已知线路保留给下方 routes 历史视图。
        if _include_routes:
            filtered_routes = _carry_forward_registration_route_events(
                task_key, selected_route, source_events, filtered_routes, steps, step_resolutions,
            )
        source_events = filtered_routes
    source_events = _correct_historical_mfa_events(task_key, run_value, source_events)
    source_events = _normalize_inline_liveness_events(task_key, source_events)
    source_events = _synthesize_c2a_note_events(task_key, run_value, source_events)
    source_events = _synthesize_summary_only_events(task_key, run_value, source_events)
    recorded_steps: set[str] = set()
    for value in _child_tasks(run_value.get("result_summary") or {}):
        step_ref = value.get("step_id") or value.get("main_step_id") or (
            _child_dispatch_step(value.get("task_type"))
            if task_key == "account_completion" and (value.get("task_id") or value.get("run_id"))
            else None
        )
        if step_ref:
            recorded_steps.add(str(step_ref))
    unmapped_activity = False
    remote_or_resource_observed = False
    for event in source_events:
        if not isinstance(event, dict):
            continue
        state = _event_state(event)
        raw = _raw_stage(event)
        detail = _event_detail(event)
        if is_task_lifecycle_stage(task_key, raw):
            # 外层账号配置覆盖网络、登录、密码及 2FA，不能把它归入任一
            # 业务阶段；单独保留证据，也避免收尾失败遮住实际失败位置。
            if state is not None:
                lifecycle = task_lifecycle.setdefault(raw, _step({"id": raw, "label": stage_label(raw), "group": "system"}, planned=False))
                _record(lifecycle, event, state, raw=_original_stage(event) or raw, child_id=None, order=order)
                explicit = explicit or bool(_event_id(event))
            continue
        recorded_id = _raw_to_main(task_key, raw, detail, steps, step_resolutions)
        if recorded_id is None and state is not None:
            # 本次配置/计划未列出的可选分支若已有真实事件，仍按稳定业务 ID 保留。
            stable_id = resolve_step(task_key, raw, detail)
            explicit_id = str(detail.get("main_step_id") or detail.get("step_id") or "")
            definitions = TASK_TEMPLATES.get(task_key, ())
            definition = next((value for value in definitions if value["id"] == (stable_id or explicit_id)), None)
            if definition is None:
                definition = next((value for value in definitions if raw in {normalize_stage(stage) for stage in value["raw_stages"]}), None)
            if definition:
                recorded_id = definition["id"]
                if not _find_step(steps, recorded_id):
                    steps.insert(max(0, len(steps) - 1), _step(definition))
        boundary_id = _remote_boundary_step(task_key, event, steps, attempts) if recorded_id is None else None
        if boundary_id:
            recorded_id = boundary_id
            boundary_step = _find_step(steps, boundary_id)
            _append_unique(boundary_step["event_ids"], _event_id(event))
            _append_unique(boundary_step["raw_stages"], _original_stage(event))
        elif state is None and recorded_id and str(detail.get("main_step_id") or "") == recorded_id:
            scoped_step = _find_step(steps, recorded_id)
            if scoped_step is not None:
                _append_unique(scoped_step["event_ids"], _event_id(event))
        if recorded_id and detail.get("evidence") not in {"not_executed", "unobserved"} and not (
            state is None and detail.get("cancelled") is True
        ):
            recorded_steps.add(recorded_id)
        elif recorded_id is None and detail.get("evidence") not in {"not_executed", "unobserved"}:
            if state is not None:
                # 仅未映射的显式阶段状态迁移视为动态分支活动，note/resource/remote 不阻断阻塞收敛。
                unmapped_activity = True
            elif str(event.get("event_type") or "").startswith(("resource.", "remote.")):
                remote_or_resource_observed = True
        if state is None:
            continue
        if detail.get("evidence") != "legacy" and (
            _event_id(event) or any(key in detail for key in ("step_id", "main_step_id", "child_step_id", "instance_id"))
        ):
            explicit = True
        main_id = recorded_id
        if main_id is None:
            item = _add_unknown(steps, _original_stage(event) or raw)
            main_id = item["id"]
        item = by_id.get(main_id) or _find_step(steps, main_id)
        if item is None:
            continue
        by_id[main_id] = item
        if "legacy_index" in event and item.get("evidence") == "explicit":
            # 旧 progress_steps 只补充缺失证据，不能覆盖 transition 事件事实。
            continue
        child_id = _progress_child_id(task_key, main_id, raw, _original_stage(event), detail)
        attempt = _record(item, event, state, raw=_original_stage(event) or raw, child_id=child_id, order=order)
        record = {**attempt, "main_step_id": main_id, "child_step_id": child_id, "label": item["label"], "sequence": order}
        # 废号写回确认只证明账号状态已保存，不能把运行中的任务标成成功。
        if main_id != "result" or raw != "account_status":
            observations.setdefault(main_id, []).append({"state": state, "event_id": _event_id(event), "raw_stage": _original_stage(event) or raw})
        attempts.append(record)
        activity.append(record)
        order += 1
    if _include_routes and selected_route and selected_route > 1 and task_key in {"registration", "registration_resume"}:
        for shared_step_id in ("network", "email", "browser"):
            shared_step = _find_step(steps, shared_step_id)
            if shared_step is None or shared_step.get("observed_order") is None:
                continue
            for prior_event in all_run_events:
                if "legacy_index" in prior_event or (_event_route_attempt_no(prior_event) or 0) <= 0:
                    continue
                if _event_state(prior_event) not in {"running", "success"}:
                    continue
                if _raw_to_main(task_key, _raw_stage(prior_event), _event_detail(prior_event), steps, step_resolutions) == shared_step_id:
                    _update_first_started(shared_step, _event_order_time(prior_event))
                    break
    if task_key == "plan_check":
        # 自动刷新是按需分支；未实际进入时不展示一张永久“未执行”的刷新卡片。
        steps = [item for item in steps if item["id"] != "refresh_token" or item.get("observed_order") is not None]
        refresh_step = _find_step(steps, "refresh_token")
        network_step = _find_step(steps, "network")
        if (
            refresh_step is not None
            and network_step is not None
            and "network" not in recorded_steps
            and not network_step.get("started_at")
        ):
            # 预检发现本地 AT 缺失或过期时，刷新发生在套餐查询申请网络之前。
            steps.remove(refresh_step)
            steps.insert(steps.index(network_step), refresh_step)
        template_order = {item["id"]: index for index, item in enumerate(steps) if item.get("group") != "unknown"}
    _project_step_instances(steps, attempts)
    selected_instances = _project_current_instances(steps) if any(
        item.get("step_instances") or any(child.get("step_instances") for child in item.get("children", []))
        for item in steps
    ) else {}
    current_attempts = _attempts_for_current_instances(attempts, selected_instances)
    current_activity = _attempts_for_current_instances(activity, selected_instances)
    _project_registration_authentication(steps, task_key, current_attempts)
    ordered = _ordered_steps(steps)
    # 一个登录子步骤成功不能遮住另一个子步骤的失败。
    unresolved = _unrecovered_failures(current_attempts)
    for item in ordered:
        if item["id"] != "result" and any(value.get("main_step_id") == item["id"] for value in unresolved):
            _state(item, "failed")
        elif item.get("children") and any(child.get("state") == "running" for child in item["children"]):
            last = next((value for value in reversed(current_attempts) if value.get("main_step_id") == item["id"]), {})
            confirmed_auth = task_key in {"registration", "registration_resume"} and item["id"] == "authenticate" and item.get("state") == "success"
            if not confirmed_auth and not (item["id"] in {"set_twofa", "set_password", "password_completion"} and last.get("state") == "success"):
                _state(item, "running")
        if item.get("state") == "success":
            for child in item.get("children", []):
                if child.get("state") == "failed" and not any(value.get("main_step_id") == item["id"] and value.get("child_step_id") == child["id"] for value in unresolved):
                    child["display_status"] = "recovered"
                    child["reason"] = "此前尝试失败，后续重试已恢复；原失败记录保留"
    outcome = _result(ordered, run_value, observations)
    structure = _project_execution(ordered, task_key, run_value, attempts)
    _close_terminal_steps(
        ordered, task_type=task_key, run=run_value, attempts=attempts, template_order=template_order,
        recorded_steps=recorded_steps, unmapped_activity=unmapped_activity,
        remote_or_resource_observed=remote_or_resource_observed,
        task_lifecycle_observed=any(item.get("observed_order") is not None for item in task_lifecycle.values()),
    )
    _skip_disabled_registration_steps(ordered, task_key, run_value, recorded_steps)
    _skip_local_inspection_branches(ordered, task_key, run_value)
    _project_record_integrity(ordered, run_value)
    if task_key in {"plan_check", "sub2api_scan", "sub2api_sync", "sub2api_manual_upload", "bulk_mutation", "bulk_terminate", "task_terminate_bulk"}:
        for partial_step in ordered:
            if partial_step["id"] in {"result", "preflight", "network"} or partial_step.get("state") != "success":
                continue
            if any(attempt.get("partial_success") is True for attempt in partial_step.get("attempts") or []) or (
                partial_step["id"] in {"plan_check", "sub2api_repair", "sub2api_sync", "bulk_mutation", "bulk_terminate"}
                and str(run_value.get("status") or "").strip().lower() == "partial_success"
            ):
                partial_step["display_status"] = "partial_success"
    source = "explicit" if explicit else "legacy_derived" if activity or task_lifecycle else "insufficient_evidence"
    has_saved_diagnostic = run_value.get('diagnostic_state') in {'ready', 'stale'}
    failure = None if has_saved_diagnostic else _failure(
        task_key, run_value, current_attempts, current_activity, source_events)
    if not has_saved_diagnostic and task_key == "plan_check" and str(run_value.get("status") or "").lower() in {"failed", "partial_success"}:
        from core.accounts.plans.errors import country_failures_from_summary
        from core.operations.errors import classify_task_error

        summary = run_value.get("result_summary") if isinstance(run_value.get("result_summary"), dict) else {}
        country_failures = (country_failures_from_summary(summary) if isinstance(summary.get("country_failures"), list)
                            else _plan_country_failures(source_events) or country_failures_from_summary(summary))
        if country_failures:
            if failure is None:
                failure = {"step_id": "plan_check", "stage": "plan_check", "label": stage_label("plan_check"),
                           "event_id": None, "evidence": "explicit", "error_info": None,
                           "reconcile_required": False, "child_task_id": None, "child_run_id": None}
            failure["country_failures"] = country_failures
            failure["message"] = "；".join(f"{item['country']}：{item['summary']}" for item in country_failures)
            failure["error_info"] = classify_task_error(
                run_value.get("error_message") or failure["message"], task_type="plan_check",
                stage=failure["stage"], task_status=str(run_value.get("status") or ""),
                result_summary={**summary, "country_failures": country_failures},
            )
        elif not summary.get("plan_check_countries"):
            # 旧单国任务没有 country 字段；只采用明确属于本 Run 的最后一次正式回执。
            # 最后回执成功时不复现此前失败，缺少归属的旧事件也不用于推断。
            single_record = next((event for event in reversed(source_events)
                                  if _event_run_id(event) == current_run
                                  and _raw_stage(event) == "plan_check"
                                  and event.get("event_type") == "promotion.query.recorded"
                                  and not _event_detail(event).get("country")
                                  and type(_event_detail(event).get("ok")) is bool), None)
            detail = _event_detail(single_record) if single_record else {}
            if detail.get("ok") is False and (detail.get("error") or detail.get("http_status")):
                info = classify_task_error(
                    detail.get("error") or f"HTTP {detail['http_status']}", task_type="plan_check",
                    stage="plan_check", task_status=str(run_value.get("status") or ""),
                    result_summary={**summary, "http_status": detail.get("http_status")},
                )
                if info:
                    failure = {**(failure or {}), "step_id": "plan_check", "stage": "plan_check",
                               "label": stage_label("plan_check"), "event_id": _event_id(single_record),
                               "evidence": "explicit", "error_info": info, "message": info["summary"],
                               "reconcile_required": bool((failure or {}).get("reconcile_required")),
                               "child_task_id": None, "child_run_id": None}
        if failure and (failure.get("error_info") or {}).get("auto_refresh_at_failed"):
            observed_stage = (
                failure.get("stage")
                if failure.get("step_id") == "refresh_token"
                and failure.get("evidence") == "explicit"
                and normalize_stage(failure.get("stage")) not in {"", "refresh_token", "plan_check", "nested_live_check"}
                else None
            )
            failure.update(step_id="refresh_token", label="刷新 AT",
                           stage=observed_stage or failure["error_info"].get("stage") or "refresh_token",
                           message=failure["error_info"]["summary"])
    diagnostic_fields = {}
    if _include_routes and 'diagnostic_state' in run_value:
        diagnostic_state = run_value['diagnostic_state']
        diagnostic_fields = {'diagnostic_state': diagnostic_state,
                             'diagnostic_revision': run_value.get('diagnostic_revision', 0),
                             'diagnostic': run_value.get('diagnostic') if diagnostic_state == 'ready' else None}
        if diagnostic_state in {'ready', 'stale'}:
            failure = diagnostic_failure(run_value)
    current = _current(ordered, current_activity, str(run_value.get("status") or ""))
    debug_pause = _project_debug_pause(ordered, run_value, current)
    _strip_private_keys(ordered)
    _strip_private_keys(task_lifecycle.values())
    if not _include_routes:
        # 线路条目只使用步骤和失败信息，修订号由外层快照生成。
        return {"main_steps": ordered, "failure": failure}
    payload = {"flow_version": 3 if route_numbers else 2, "selected_route_attempt_no": selected_route, "steps": ordered, "run": {"id": run_value.get("id"), "status": run_value.get("status"), "progress_stage": run_value.get("progress_stage"), "result_summary": run_value.get("result_summary") or {}}, "events": attempts, "failure": failure, "history_unknown": [{"event_id": _event_id(value), "reason": value.get("unknown_reason")} for value in unknown_events]}
    payload["debug_pause"] = debug_pause
    payload.update(diagnostic_fields)
    payload["task_lifecycle"] = list(task_lifecycle.values())
    revision = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]
    result = {
        "task_id": int(task_id), "run_id": int(run_id), "flow_version": 3 if route_numbers else 2,
        "revision": revision, "source": source, "main_steps": ordered,
        "current": current,
        "structure": structure,
        "outcome": outcome, "failure": failure, **diagnostic_fields,
        "task_lifecycle": list(task_lifecycle.values()),
        "selected_route_attempt_no": selected_route,
        "time_basis": {
            "run_duration_ms": run_value.get("duration_ms"),
            "step_duration": "selected_route_attempt",
            "history_duration": "per_route_attempt",
        },
    }
    if debug_pause:
        result["debug_pause"] = debug_pause
    if unknown_events:
        result["history_unknown"] = [
            {
                "event_id": _event_id(value),
                "run_id": _event_run_id(value),
                "route_attempt_no": _event_route_attempt_no(value),
                "stage": _original_stage(value),
                "state": _event_state(value),
                "created_at": _event_time(value),
                "reason": value.get("unknown_reason") or "无法安全归属当前执行",
                "message": _safe_message(_event_detail(value).get("message") or value.get("message")),
            }
            for value in unknown_events
        ]
    if route_numbers:
        route_items = []
        route_source_events = [dict(value) for value in (events or []) if isinstance(value, dict)]
        route_source_events.extend(_legacy_events(run_value))
        route_source_events = [value for value in route_source_events
                               if _event_run_id(value) == current_run
                               or (_event_run_id(value) is None and not explicit_run_ids)]
        route_meta = {}
        data = run_value.get("data") if isinstance(run_value.get("data"), dict) else {}
        for owner in (run_value, data):
            for item in owner.get("route_attempts") or [] if isinstance(owner.get("route_attempts"), list) else []:
                if isinstance(item, dict):
                    try:
                        route_meta[int(item.get("route_attempt_no"))] = item
                    except (TypeError, ValueError):
                        continue
        for route_no in route_numbers:
            route_events = [value for value in route_source_events if _event_route_attempt_no(value) == route_no]
            if not route_events and route_no != selected_route:
                continue
            history = route_meta.get(route_no) or {}
            if not route_events and route_no == selected_route:
                route_items.append({
                    "route_attempt_no": route_no,
                    "selected": True,
                    "status": run_value.get("status"),
                    "retry_kind": history.get("retry_kind"),
                    "retry_reason": _safe_message(history.get("retry_reason")),
                    "started_at": run_value.get("started_at"),
                    "completed_at": run_value.get("completed_at"),
                    "steps": ordered,
                    "failure": failure,
                })
                continue
            route_run = dict(run_value)
            route_run.pop("progress_steps", None)
            route_run["route_attempt_no"] = route_no
            route_run["route_attempts"] = []
            history_status = str(history.get("status") or "").lower()
            route_run["status"] = (
                "failed" if history_status in {"retried", "failed", "error"} and any(_event_state(value) == "failed" for value in route_events)
                else history.get("status")
                or ("running" if route_no == selected_route and str(run_value.get("status") or "").lower() in _ACTIVE_PROGRESS_STATUSES else "failed" if any(_event_state(value) == "failed" for value in route_events) else "success")
            )
            route_snapshot = build_progress_snapshot(
                task_id, run_id, task_type, route_run, route_events,
                _include_routes=False, _step_resolutions=step_resolutions,
            )
            route_items.append({
                "route_attempt_no": route_no,
                "selected": route_no == selected_route,
                "status": route_run.get("status"),
                "retry_kind": history.get("retry_kind"),
                "retry_reason": _safe_message(history.get("retry_reason")),
                "started_at": history.get("started_at") or next((value.get("started_at") for value in route_snapshot["main_steps"] if value.get("started_at")), None),
                "completed_at": history.get("completed_at"),
                "steps": route_snapshot["main_steps"],
                "failure": failure if route_no == selected_route and diagnostic_fields.get('diagnostic_state') in {'ready','stale'} else route_snapshot.get("failure"),
            })
        result["routes"] = route_items
    return result
