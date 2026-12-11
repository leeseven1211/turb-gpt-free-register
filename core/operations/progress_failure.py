"""从当前执行与阶段证据投影失败摘要。"""
from __future__ import annotations

from typing import Any, Iterable

from core.operations import stages
from core.operations.progress_attempts import _unrecovered_failures
from core.operations.progress_events import (
    _event_detail,
    _event_id,
    _event_run_id,
    _event_state,
    _raw_stage,
    _safe_message,
)
from core.operations.progress_outcome import _child_tasks
from core.operations.stages import flow_for, normalize_stage, stage_label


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
        if saved_stage or saved_event_id:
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
        else stages.resolve_step(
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


def _plan_country_failures(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按当前 Run 的最后一次逐国回执投影固定错误分类。"""
    from core.accounts.plans.errors import country_failures_from_events

    return country_failures_from_events([
        {**event, "stage": _raw_stage(event), "detail": _event_detail(event), "event_id": _event_id(event)}
        for event in events
    ])


def project_plan_failure(
    failure: dict[str, Any] | None, run_value: dict[str, Any],
    source_events: list[dict[str, Any]], current_run: str,
) -> dict[str, Any] | None:
    """为历史套餐检查补齐当前 Run 的失败回执。"""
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
    return failure
