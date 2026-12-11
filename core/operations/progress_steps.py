"""阶段模板、子步骤与阶段状态。"""
from __future__ import annotations

from typing import Any

from core.operations import stages
from core.operations.progress_events import _time_value
from core.operations.stages import (
    PASSWORD_COMPLETION_STAGES,
    PASSWORD_RESET_AUTH_STAGES,
    PASSWORD_RESET_SUB_STAGES,
    REGISTRATION_AUTH_STAGES,
    STAGES,
    flow_for,
    normalize_stage,
    stage_label,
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
        resolved = stages.resolve_step(task_type, raw, detail)
    else:
        # 默认模板映射只取原始阶段和显式步骤 ID，当前计划的过滤仍按各自快照执行。
        explicit = str(detail.get("main_step_id") or detail.get("step_id") or "").strip()
        key = (raw, explicit)
        if key not in resolutions:
            resolutions[key] = stages.resolve_step(task_type, raw, {"main_step_id": explicit})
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
