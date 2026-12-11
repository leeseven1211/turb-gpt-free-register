"""单个注册任务的列表与进度摘要。"""
from __future__ import annotations

from core.operations.presentation import public_progress_snapshot, public_result_status
from webui.presentation.job_diagnostics import _refined_job_error_info, _refine_stored_diagnostic


def _compact_job_for_list(row: dict, *, include_progress: bool = True, summarize_routes: bool = False,
                          public_status: bool = False) -> dict:
    """注册任务列表轻量对象：只返回表格展示和按钮判断需要的字段。"""
    out = {
        "id": row.get("id"),
        "status": public_result_status(row.get("status"), row) if public_status else row.get("status"),
    }
    source = row.get('progress') if isinstance(row.get('progress'), dict) and 'diagnostic_state' in row['progress'] else row
    if 'diagnostic_state' in source:
        out.update({key: source.get(key) for key in ('diagnostic_state','diagnostic_revision','diagnostic')})
    config_snapshot = row.get("config_snapshot")
    if not isinstance(config_snapshot, dict):
        row_data = row.get("data")
        config_snapshot = row_data.get("config_snapshot") if isinstance(row_data, dict) else None
    registration_driver = (
        config_snapshot.get("registration_driver")
        if isinstance(config_snapshot, dict)
        else row.get("registration_driver")
    )
    if registration_driver:
        out["registration_driver"] = str(registration_driver)
    for key in (
        "parent_job_id", "root_job_id", "retry_attempt", "email", "started_at", "completed_at",
        "email_source",
        "display_status", "retryable", "retry_action", "retry_label",
        "manual_otp_required", "proxy_provider", "proxy_status", "proxy_endpoint",
        "proxy_exit_ip", "proxy_region", "proxy_acquired_at", "proxy_expires_at",
        "batch_id", "batch_index", "batch_size", "batch_workers",
        "progress_stage", "progress_updated_at", "progress_steps",
        "operation_task_id", "operation_run_id", "progress",
        "route_attempt_no", "route_attempts", "internal_retry_count",
        "internal_retry_kind", "internal_retry_last_reason",
        "legacy_retry_timing",
        "otp_evidence", "otp_request_count", "otp_failure_code",
        "debug_enabled", "debug_state", "debug_hold_until", "debug_pause_reason",
        "debug_capture_summary",
        "failure_diagnostics_state", "failure_diagnostics_category",
        "failure_diagnostics_failure_reason", "failure_diagnostics_summary",
    ):
        if not include_progress and key in {"progress", "progress_steps", "route_attempts"}:
            continue
        value = row.get(key)
        if public_status and key == "display_status":
            value = public_result_status(value, row)
        if value is not None and value != "" and value is not False:
            out[key] = value
    err = str(row.get("error_message") or "").strip()
    if err:
        # 列表只需要摘要；完整错误和堆栈看“任务日志”。
        out["error_message"] = err[:240] + ("…" if len(err) > 240 else "")
        out["error_info"] = _refined_job_error_info(row, public_status=public_status)
    elif public_status and out["status"] == "failed":
        out["error_info"] = _refined_job_error_info(row, public_status=True)
    if out.get("diagnostic") is not None:
        out["diagnostic"] = _refine_stored_diagnostic(
            row, out["diagnostic"], public_status=public_status,
        )
    if (
        str(row.get("status") or "") == "success"
        and "代理线路瞬时失败，准备换线重试" in err
        and not int(row.get("internal_retry_count") or 0)
    ):
        # 兼容结构化自动重试字段上线前的成功任务（例如 #749）。
        out["internal_retry_count"] = 1
        out["internal_retry_kind"] = "proxy_rotation"
        out["internal_retry_last_reason"] = err[:300]
        out["warning_summary"] = err[:300]
        # Older rows only kept one timestamp per stage and overwrote the end
        # after route retry.  Those durations cannot be repaired reliably.
        out["legacy_retry_timing"] = True
        out.pop("error_message", None)
        out.pop("error_info", None)
    # 未加载完整快照时沿用已绑定的执行身份；尚无映射的旧 Job 沿用原编号。
    if include_progress and not out.get("progress"):
        from core.operations.progress import build_progress_snapshot

        task_id, run_id = 0, int(row.get('id') or 0)
        if row.get('operation_task_id') and row.get('operation_run_id'):
            task_id, run_id = int(row['operation_task_id']), int(row['operation_run_id'])
        out["progress"] = build_progress_snapshot(task_id, run_id, str(row.get("job_type") or "registration"),
                                                  {**row, 'id': run_id, "error_message": err}, [])
    if summarize_routes and isinstance(out.get("progress"), dict):
        # 已有统一主步骤时不再重复发送旧步骤；旧来源的 fallback 仍保留原始证据。
        source_progress = row.get("progress")
        if isinstance(source_progress, dict) and source_progress.get("main_steps"):
            out.pop("progress_steps", None)
        progress = out["progress"]
        out["progress"] = {
            **progress,
            "routes": [{key: value for key, value in route.items() if key != "steps"}
                       for route in progress.get("routes") or []],
        }
    if public_status and isinstance(out.get("progress"), dict):
        out["progress"] = public_progress_snapshot(out["progress"])
    return out
