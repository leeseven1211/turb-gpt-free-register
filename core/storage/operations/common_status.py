"""任务运行、账号兼容状态和旧注册阶段的读模型。"""
from __future__ import annotations

import json
from typing import Any, Iterable

from core.operations.stages import stage_label

from .common_values import _legacy_account_timestamp, _legacy_registration_timestamp


_TERMINAL_STATUSES = {
    "success", "partial_success", "failed", "stopped", "cancelled", "interrupted",
    "deactivated", "unsupported", "attention_required",
}


_ACTIVE_RUN_STATUSES = frozenset({"queued", "running", "cancelling", "settling", "stopping", "waiting"})


_ACTIVE_RUN_STATUS_SQL = "'queued','running','cancelling','settling','stopping','waiting'"


_TERMINAL_STATUS_SQL = "'success','partial_success','failed','stopped','cancelled','interrupted','deactivated','unsupported','attention_required'"


_REGISTRATION_CHECKPOINTS = (
    "created", "email_claimed", "auth_started", "password_request_started",
    "password_confirmed", "otp_started", "otp_confirmed", "account_request_started",
    "account_confirmed", "token_obtained", "core_persisted", "postprocessing",
    "completed", "manual_reconcile", "failed",
)


_LEGACY_REGISTRATION_CHECKPOINT_MAP = {
    "registered": "core_persisted",
    "email_verification_pending": "account_request_started",
}


def _account_extra(account: dict | None) -> dict:
    raw = (account or {}).get("extra_json") or {}
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (TypeError, ValueError):
            raw = {}
    return dict(raw) if isinstance(raw, dict) else {}


def _account_state(account: dict | None) -> dict[str, str]:
    if not account:
        return {
            "checkpoint": "created", "remote_identity_state": "not_started",
            "remote_account_state": "not_started", "local_account_state": "none",
            "target_status": "not_created",
        }
    account_status = str(account.get("account_status") or "").strip().lower()
    if account_status == "deactivated" or account.get("deactivated") is True:
        return {
            "checkpoint": "failed", "remote_identity_state": "confirmed",
            "remote_account_state": "confirmed", "local_account_state": "persisted",
            "target_status": "deactivated",
        }
    extra = _account_extra(account)
    legacy_checkpoint = str(extra.get("registration_checkpoint") or "").strip().lower()
    checkpoint = _LEGACY_REGISTRATION_CHECKPOINT_MAP.get(legacy_checkpoint, legacy_checkpoint)
    has_token = bool(str(account.get("access_token") or "").strip())
    if has_token:
        return {
            "checkpoint": checkpoint if checkpoint in _REGISTRATION_CHECKPOINTS else "core_persisted",
            "remote_identity_state": "confirmed", "remote_account_state": "confirmed",
            "local_account_state": "persisted", "target_status": "account_available",
        }
    if legacy_checkpoint == "email_verification_pending":
        return {
            "checkpoint": "account_request_started", "remote_identity_state": "confirmed",
            "remote_account_state": "request_unknown", "local_account_state": "none",
            "target_status": "email_verification_pending",
        }
    return {
        "checkpoint": checkpoint if checkpoint in _REGISTRATION_CHECKPOINTS else "created",
        "remote_identity_state": "not_started", "remote_account_state": "not_started",
        "local_account_state": "none",
        "target_status": "attention_required",
    }


def _account_is_deactivated(account: dict | None) -> bool:
    return any(
        str((account or {}).get(key) or "").strip().lower() == "deactivated"
        for key in ("account_status", "codex_status", "codex_credential_state")
    )


def _status(value: Any) -> str:
    status = str(value or "queued").strip().lower()
    return "queued" if status == "pending" else status


def _select_current_run(runs: Iterable[dict]) -> dict | None:
    """选择任务当前执行实例，活动 attempt 永远优先于历史终态。"""
    candidates = [dict(run) for run in runs if run]
    if not candidates:
        return None
    active = [run for run in candidates if str(run.get("status") or "").lower() in _ACTIVE_RUN_STATUSES]
    candidates = active or candidates
    return max(
        candidates,
        key=lambda run: (int(run.get("run_no") or 0), int(run.get("id") or 0)),
    )


def _select_latest_run(runs: Iterable[dict]) -> dict | None:
    """公开展示采用最新运行；执行和动作受理继续使用当前活动运行。"""
    return max((dict(run) for run in runs if run),
               key=lambda run: (int(run.get('run_no') or 0), int(run.get('id') or 0)), default=None)


def _normalize_compatibility_run(run: dict) -> dict:
    """Overlay a compatibility run with its source row, if that row still exists."""
    effective_status = run.pop("effective_status", None)
    effective_stage = run.pop("effective_progress_stage", None)
    effective_created_at = run.pop("effective_created_at", None)
    effective_started_at = run.pop("effective_started_at", None)
    run.pop("effective_created_at_sort", None)
    effective_completed_at = run.pop("effective_completed_at", None)
    # 列表已用 SQL 投影错误正文，重复归一化不能把该正文清空；显式 NULL 仍按来源事实清空。
    effective_error_message = run.pop("effective_error_message", run.get("error_message"))
    debug_pause = run.pop("effective_debug_pause", None)
    run.pop("debug_pause", None)
    if effective_status:
        run["status"] = _status(effective_status)
    if effective_stage is not None:
        run["progress_stage"] = effective_stage
    source_system = str(run.get("source_system") or "")
    timestamp_normalizer = (
        _legacy_registration_timestamp
        if source_system == "registration_jobs"
        else _legacy_account_timestamp
        if source_system == "account_action_tasks"
        else None
    )
    if effective_created_at is not None and timestamp_normalizer:
        normalized_created_at = timestamp_normalizer(effective_created_at)
        if normalized_created_at is not None:
            run["created_at"] = normalized_created_at.isoformat()
    if effective_started_at is not None:
        normalized_started_at = (
            timestamp_normalizer(effective_started_at)
            if timestamp_normalizer else None
        )
        run["started_at"] = (
            normalized_started_at.isoformat()
            if normalized_started_at is not None else effective_started_at
        )
    if source_system == "registration_jobs":
        run["progress_steps"] = _normalize_legacy_registration_progress_steps(
            run.get("progress_steps")
        )
    if effective_completed_at is not None:
        normalized_completed_at = (
            timestamp_normalizer(effective_completed_at)
            if timestamp_normalizer else None
        )
        run["completed_at"] = (
            normalized_completed_at.isoformat()
            if normalized_completed_at is not None else effective_completed_at
        )
    elif source_system in {"registration_jobs", "account_action_tasks"}:
        run["completed_at"] = None
    if source_system in {"registration_jobs", "account_action_tasks"}:
        run["error_message"] = effective_error_message
        if run.get("status") in _ACTIVE_RUN_STATUSES:
            run["error_category"] = None
            run["error_code"] = None
    if source_system == "registration_jobs" and run.get("status") in _ACTIVE_RUN_STATUSES and isinstance(debug_pause, dict):
        pause = {"state": "paused"}
        for key in ("paused_at", "hold_until"):
            try:
                stamp = _legacy_registration_timestamp(debug_pause.get(key))
            except (TypeError, ValueError, OverflowError):
                stamp = None
            pause[key] = stamp.isoformat() if stamp is not None else None
        run["debug_pause"] = pause
    return run


def _normalize_legacy_registration_progress_steps(value: Any) -> Any:
    """仅在统一读模型中归一化旧注册阶段的时间字段。"""
    if not isinstance(value, dict):
        return value
    normalized = dict(value)
    for key, raw_step in value.items():
        if not isinstance(raw_step, dict):
            continue
        step = dict(raw_step)
        for stamp_key in ("started_at", "completed_at"):
            try:
                parsed = _legacy_registration_timestamp(step.get(stamp_key))
            except (TypeError, ValueError, OverflowError):
                parsed = None
            if parsed is not None:
                step[stamp_key] = parsed.isoformat()
        normalized[key] = step
    return normalized


def _apply_current_run_projection(task: dict, run: dict | None) -> dict:
    """把当前 attempt 的执行态覆盖到逻辑任务读模型上。"""
    current = run or {}
    task.update(diagnostic=current.get('diagnostic'), diagnostic_state=current.get('diagnostic_state', 'legacy'),
                diagnostic_revision=current.get('diagnostic_revision') or 0)
    if not run:
        return task
    status = str(run.get("status") or task.get("status") or "queued").lower()
    task["last_run_id"] = run.get("id")
    task["status"] = status
    task.pop("debug_pause", None)
    if run.get("debug_pause"):
        task["debug_pause"] = dict(run["debug_pause"])
    if str(run.get("source_system") or "") in {"registration_jobs", "account_action_tasks"} and run.get("created_at"):
        task["created_at"] = run["created_at"]
    if run.get("progress_stage"):
        task["current_stage"] = run.get("progress_stage")
    elif status == "queued":
        task["current_stage"] = "queued"
    if status in _ACTIVE_RUN_STATUSES:
        task["completed_at"] = None
        task["error_category"] = None
        task["error_code"] = None
        task["error_message"] = None
        task["next_actions"] = []
    else:
        task["completed_at"] = run.get("completed_at")
        task["error_category"] = run.get("error_category")
        task["error_code"] = run.get("error_code")
        task["error_message"] = run.get("error_message")
    task["result_summary"] = run.get("result_summary")
    summary = run.get("result_summary") if isinstance(run.get("result_summary"), dict) else {}
    data = run.get("data") if isinstance(run.get("data"), dict) else {}
    task["failure_stage"] = summary.get("failure_stage") or data.get("failure_stage")
    task["failure_event_id"] = summary.get("failure_event_id") or data.get("failure_event_id")
    task["current_stage_label"] = stage_label(task.get("current_stage"))
    task["failure_stage_label"] = stage_label(task["failure_stage"]) if task["failure_stage"] else None
    return task
