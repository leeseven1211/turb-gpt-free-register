"""从旧业务摘要和备注重建明确的阶段证据。"""
from __future__ import annotations

from typing import Any

from core.operations.progress_events import _event_detail, _event_state, _raw_stage, _safe_message
from core.operations.stages import flow_for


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
    "sentinel_maintenance_check",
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
    return [*events, *synthesized]
