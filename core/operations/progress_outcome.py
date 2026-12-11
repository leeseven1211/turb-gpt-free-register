"""当前步骤、任务结果与次级执行状态。"""
from __future__ import annotations

from typing import Any

from core.operations.progress_events import _safe_message, _time_value
from core.operations.progress_steps import _find_step, _state

_ACTIVE_PROGRESS_STATUSES = {"queued", "running", "stopping", "cancelling", "settling", "waiting"}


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


def _child_dispatch_step(task_type: str | None) -> str | None:
    if task_type in {"token_refresh", "refresh_token", "live_check"}:
        return "refresh_dispatch"
    if task_type in {"account_setup", "account_setup_retry", "password_setup", "password_change", "password_reset_required", "twofa_setup", "twofa_change", "twofa_retry"}:
        return "account_setup_dispatch"
    if task_type == "codex_retry":
        return "codex_dispatch"
    return None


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
