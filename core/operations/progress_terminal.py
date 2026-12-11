"""根据任务终态、回执与阶段证据收口。"""
from __future__ import annotations

from typing import Any

from core.operations.progress_attempts import _unrecovered_failures
from core.operations.progress_events import _event_detail, _raw_stage, _time_value
from core.operations.progress_steps import _raw_to_main, _state
from core.operations.stages import normalize_stage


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
