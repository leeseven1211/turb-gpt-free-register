"""阶段实例、当前实例和注册认证投影。"""
from __future__ import annotations

from typing import Any

from core.operations.progress_events import _time_value
from core.operations.progress_steps import _append_unique, _find_step, _state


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
