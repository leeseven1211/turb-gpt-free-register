"""任务记录的错误摘要与历史诊断展示。"""
from __future__ import annotations

import re
from copy import deepcopy

from core.operations.errors import classify_task_error


def _job_error_info(row: dict, *, public_status: bool = False) -> dict | None:
    """只用同一 Roxy 任务保存的明确诊断细化展示，不改写任务结果。"""
    progress = row.get('progress') if isinstance(row.get('progress'), dict) else {}
    state = progress.get('diagnostic_state', row.get('diagnostic_state'))
    if state == 'stale':
        return None
    if state == 'ready':
        from core.operations.presentation import diagnostic_failure

        failure = diagnostic_failure(progress if progress.get('diagnostic_state') else row) or {}
        return failure.get('error_info')
    message = row.get("error_message")
    kwargs = {
        "stage": str(row.get("progress_stage") or ""),
        "task_type": str(row.get("job_type") or "registration"),
    }
    if public_status:
        summary = row.get("result_summary")
        kwargs.update({
            "error_code": str(row.get("error_code") or ""),
            "result_summary": summary if isinstance(summary, dict) else row,
            "task_status": str(row.get("status") or ""),
        })
    info = classify_task_error(message, **kwargs)
    snapshot = row.get("config_snapshot")
    if not isinstance(snapshot, dict):
        data = row.get("data")
        snapshot = data.get("config_snapshot") if isinstance(data, dict) else {}
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    if (
        ((info or {}).get("code") in {"unknown.unclassified", "password_page_error"}
         or str((info or {}).get("code") or "").endswith("_failure_diagnostics_missing"))
        and row.get("job_type") in {"registration", "registration_resume"}
        and row.get("status") in {"failed", "request_unknown"}
        and (snapshot.get("registration_driver") or row.get("registration_driver")) == "roxy"
        and kwargs["stage"] in {"login_password", "complete"}
        and type(row.get("id")) is int
    ):
        for key in ("debug_capture_summary", "failure_diagnostics_summary"):
            capture = row.get(key)
            capture = capture if isinstance(capture, dict) else {}
            saved_error = capture.get("error_info")
            saved_error = saved_error if isinstance(saved_error, dict) else {}
            if (
                type(capture.get("job_id")) is int and capture["job_id"] == row["id"]
                and capture.get("capture_mode") in {"full", "failure_only"}
                and capture.get("failure_stage") == "login_password"
                and saved_error.get("code") == saved_error.get("cause_code") == "password_change_required"
            ):
                return classify_task_error(
                    message, stage="login_password", task_type=kwargs["task_type"],
                    result_summary={"cause_code": "password_change_required"},
                )
    summary = row.get("debug_capture_summary")
    summary = summary if isinstance(summary, dict) else {}
    saved = summary.get("error_info")
    saved = saved if isinstance(saved, dict) else {}
    if (
        (info or {}).get("code") == "external.email"
        and re.search(r"(?<![\w])otp_request_unconfirmed:\s*验证码请求缺少页面或网络确认", str(message))
        and row.get("job_type") in {"registration", "registration_resume"}
        and row.get("status") in {"failed", "request_unknown"} and row.get("debug_enabled") is True
        and (snapshot.get("registration_driver") or row.get("registration_driver")) == "roxy"
        and kwargs["stage"] in {"email_otp", "complete"} and summary.get("failure_stage") == "email_otp"
        and type(row.get("id")) is int and type(summary.get("job_id")) is int
        and summary["job_id"] == row["id"] and summary.get("capture_mode") == "full"
        and type(summary.get("run_id")) is int and summary["run_id"] > 0
        and bool(summary.get("execution_id"))
        and (row.get("run_id") is None or row["run_id"] == summary["run_id"])
        and (not row.get("execution_id") or row["execution_id"] == summary["execution_id"])
        and saved.get("code") == saved.get("cause_code") == "email_otp_no_mail"
        and saved.get("otp_request_accepted") is True
    ):
        refined = classify_task_error(
            message, stage="email_otp", task_type=kwargs["task_type"],
            result_summary={"cause_code": "email_otp_no_mail"},
        )
        if refined is not None:
            return {**refined, "otp_request_accepted": True}
    # 不信任任意保存的展示字段；固定原因码重新交给统一分类器，沿用原未知语义。
    if (
        (info or {}).get("code") == "email_submit_unconfirmed"
        and row.get("job_type") in {"registration", "registration_resume"}
        and row.get("status") in {"failed", "request_unknown"}
        and row.get("debug_enabled") is True
        and (snapshot.get("registration_driver") or row.get("registration_driver")) == "roxy"
        and kwargs["stage"] in {"submit_email", "auth_redirect", "complete"}
        and type(row.get("id")) is int and type(summary.get("job_id")) is int
        and summary["job_id"] == row["id"]
        and summary.get("capture_mode") == "full"
        and summary.get("failure_stage") in {"submit_email", "auth_redirect"}
        and kwargs["stage"] in {summary["failure_stage"], "complete"}
        and saved.get("code") == saved.get("cause_code") == "auth_cloudflare_challenge"
    ):
        return classify_task_error(
            message, stage=summary["failure_stage"], task_type=kwargs["task_type"],
            result_summary={"cause_code": "auth_cloudflare_challenge"},
        )
    return info


def _refined_job_error_info(row: dict, *, public_status: bool = False) -> dict | None:
    """历史 ready 诊断仍显示通用内核码时，用原始错误重算具体原因；不改库。"""
    info = _job_error_info(row, public_status=public_status)
    if not isinstance(info, dict) or info.get("code") not in {
            "sentinel_rs_registration_failed", "sentinel_rs_result_invalid"}:
        return info
    message = row.get("error_message")
    if not message:
        return info
    kwargs = {
        "stage": str(row.get("progress_stage") or ""),
        "task_type": str(row.get("job_type") or "registration"),
    }
    if public_status:
        summary = row.get("result_summary")
        kwargs.update({
            # 通用内核码会压过原文细化；这里必须让内核原文决定具体原因。
            "error_code": "",
            "result_summary": summary if isinstance(summary, dict) else row,
            "task_status": str(row.get("status") or ""),
        })
    refined = classify_task_error(message, **kwargs)
    if not isinstance(refined, dict):
        return info
    if refined.get("code") in {
            "", "unknown.unclassified", "registration_failure_diagnostics_missing",
            "sentinel_rs_registration_failed", "sentinel_rs_result_invalid"}:
        return info
    return refined


def _refine_stored_diagnostic(row: dict, diagnostic, *, public_status: bool = False):
    """只修正显示层的通用内核主因；保存的诊断修订保持不变。"""
    if not isinstance(diagnostic, dict):
        return diagnostic
    primary = diagnostic.get("primary")
    if not isinstance(primary, dict):
        return diagnostic
    reason_code = str(primary.get("reason_code") or "")
    if reason_code in {"email_otp_no_mail", "protocol_session_incomplete"}:
        try:
            from core.operations.diagnostics.catalog import get_reason

            category = get_reason(reason_code).category
        except Exception:
            return diagnostic
        if category == primary.get("category"):
            return diagnostic
        refined = deepcopy(diagnostic)
        refined["primary"] = {**primary, "category": category}
        return refined
    if reason_code != "sentinel_rs_registration_failed":
        return diagnostic
    info = _refined_job_error_info(row, public_status=public_status)
    if not isinstance(info, dict):
        return diagnostic
    code = str(info.get("code") or "")
    if not code or code == "sentinel_rs_registration_failed":
        return diagnostic
    try:
        from core.operations.diagnostics.catalog import get_reason

        category = get_reason(code).category
    except Exception:
        return diagnostic
    refined = deepcopy(diagnostic)
    refined["primary"] = {**primary, "reason_code": code, "category": category}
    return refined
