"""当前 Run、线路切换和历史线路投影。"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Iterable

from core.operations.progress_events import (
    _event_detail,
    _event_is_job_level,
    _event_route_attempt_no,
    _event_run_id,
    _event_state,
    _raw_stage,
    _safe_message,
)
from core.operations.progress_legacy import (
    _correct_historical_mfa_events,
    _legacy_events,
    _normalize_inline_liveness_events,
)
from core.operations.progress_outcome import _ACTIVE_PROGRESS_STATUSES
from core.operations.progress_steps import _find_step, _raw_to_main
from core.operations.progress_summary_events import (
    _synthesize_c2a_note_events,
    _synthesize_summary_only_events,
)
from core.operations.runtime import DIAGNOSTIC_OBSERVATION_EVENT_TYPE
from core.operations.stages import is_task_lifecycle_stage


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


@dataclass
class RunEvents:
    current: list[dict[str, Any]]
    all_run: list[dict[str, Any]]
    unknown: list[dict[str, Any]]
    explicit_run_ids: set[str]
    route_numbers: list[int]
    selected_route: int | None


def select_run_events(
    run_id: int, task_key: str, run_value: dict[str, Any], events: Iterable[dict[str, Any]] | None,
    steps: list[dict[str, Any]], step_resolutions: dict[tuple[str, str], str | None], *,
    include_routes: bool,
) -> RunEvents:
    """按已有 Run 和线路归属选取事件并适配历史记录。"""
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
        if include_routes:
            filtered_routes = _carry_forward_registration_route_events(
                task_key, selected_route, source_events, filtered_routes, steps, step_resolutions,
            )
        source_events = filtered_routes
    source_events = _correct_historical_mfa_events(task_key, run_value, source_events)
    source_events = _normalize_inline_liveness_events(task_key, source_events)
    source_events = _synthesize_c2a_note_events(task_key, run_value, source_events)
    source_events = _synthesize_summary_only_events(task_key, run_value, source_events)
    return RunEvents(source_events, all_run_events, unknown_events, explicit_run_ids, route_numbers, selected_route)


def project_route_history(
    build_snapshot: Callable[..., dict[str, Any]], task_id: int, run_id: int, task_type: str,
    run_value: dict[str, Any], events: Iterable[dict[str, Any]] | None, run_events: RunEvents,
    ordered: list[dict[str, Any]], failure: dict[str, Any] | None, diagnostic_fields: dict[str, Any],
    step_resolutions: dict[tuple[str, str], str | None],
) -> list[dict[str, Any]]:
    """用同一快照入口投影各线路，沿用阶段解析缓存。"""
    current_run = str(run_id)
    route_numbers = run_events.route_numbers
    selected_route = run_events.selected_route
    explicit_run_ids = run_events.explicit_run_ids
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
        route_snapshot = build_snapshot(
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
    return route_items
