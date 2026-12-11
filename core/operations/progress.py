"""统一任务的进度、阶段快照和失败摘要投影。"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable

from core.operations.presentation import diagnostic_failure
from core.operations.progress_attempts import _record as _record
from core.operations.progress_attempts import _unrecovered_failures
from core.operations.progress_events import (
    _event_detail,
    _event_id,
    _event_order_time,
    _event_route_attempt_no,
    _event_run_id,
    _event_state,
    _event_time,
    _original_stage,
    _raw_stage,
    _safe_message,
)
from core.operations.progress_execution import _project_execution
from core.operations.progress_failure import _failure, project_plan_failure
from core.operations.progress_instances import (
    _attempts_for_current_instances,
    _project_current_instances,
    _project_registration_authentication,
    _project_step_instances,
)
from core.operations.progress_observations import observe_stages
from core.operations.progress_outcome import (
    _child_dispatch_step,
    _child_tasks,
    _current,
    _project_debug_pause,
    _project_record_integrity,
    _result,
    _skip_disabled_registration_steps,
)
from core.operations.progress_routes import project_route_history, select_run_events
from core.operations.progress_steps import (
    _find_step,
    _ordered_steps,
    _raw_to_main,
    _state,
    _step,
    _template,
    _update_first_started,
)
from core.operations.progress_terminal import _close_terminal_steps
from core.operations.registration_progress_summary import (
    registration_progress_summary as registration_progress_summary,
)
from core.operations.stages import flow_for


def _strip_private_keys(steps: Iterable[dict[str, Any]]) -> None:
    for item in steps:
        for key in [name for name in item if name.startswith("_")]:
            item.pop(key, None)
        for child in item.get("children") or []:
            for key in [name for name in child if name.startswith("_")]:
                child.pop(key, None)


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
    run_events = select_run_events(
        run_id, task_key, run_value, events, steps, step_resolutions, include_routes=_include_routes,
    )
    source_events = run_events.current
    selected_route = run_events.selected_route
    route_numbers = run_events.route_numbers
    unknown_events = run_events.unknown
    observed = observe_stages(task_key, run_value, steps, source_events, step_resolutions)
    recorded_steps = observed.recorded_steps
    attempts = observed.attempts
    task_lifecycle = observed.lifecycle
    if _include_routes and selected_route and selected_route > 1 and task_key in {"registration", "registration_resume"}:
        for shared_step_id in ("network", "email", "browser"):
            shared_step = _find_step(steps, shared_step_id)
            if shared_step is None or shared_step.get("observed_order") is None:
                continue
            for prior_event in run_events.all_run:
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
    current_activity = _attempts_for_current_instances(observed.activity, selected_instances)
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
    outcome = _result(ordered, run_value, observed.states)
    structure = _project_execution(ordered, task_key, run_value, attempts)
    _close_terminal_steps(
        ordered, task_type=task_key, run=run_value, attempts=attempts, template_order=template_order,
        recorded_steps=recorded_steps, unmapped_activity=observed.unmapped_activity,
        remote_or_resource_observed=observed.remote_or_resource_observed,
        task_lifecycle_observed=any(item.get("observed_order") is not None for item in task_lifecycle.values()),
    )
    _skip_disabled_registration_steps(ordered, task_key, run_value, recorded_steps)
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
    source = "explicit" if observed.explicit else "legacy_derived" if observed.activity or task_lifecycle else "insufficient_evidence"
    has_saved_diagnostic = run_value.get('diagnostic_state') in {'ready', 'stale'}
    failure = None if has_saved_diagnostic else _failure(
        task_key, run_value, current_attempts, current_activity, source_events)
    if not has_saved_diagnostic and task_key == "plan_check" and str(run_value.get("status") or "").lower() in {"failed", "partial_success"}:
        failure = project_plan_failure(failure, run_value, source_events, str(run_id))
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
        result["routes"] = project_route_history(
            build_progress_snapshot, task_id, run_id, task_type, run_value, events, run_events,
            ordered, failure, diagnostic_fields, step_resolutions,
        )
    return result
