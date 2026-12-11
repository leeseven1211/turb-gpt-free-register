"""历史快照、内联阶段和旧业务摘要的事件适配。"""
from __future__ import annotations

from typing import Any

from core.operations.progress_events import (
    _event_detail,
    _event_state,
    _original_stage,
    _raw_stage,
    _safe_message,
    _time_value,
)
from core.operations.progress_outcome import _ACTIVE_PROGRESS_STATUSES
from core.operations.stages import normalize_step_state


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
