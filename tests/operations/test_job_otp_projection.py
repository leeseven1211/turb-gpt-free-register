"""注册批次与日志的历史验证码证据和请求受理语义。"""
from copy import deepcopy
import json
from unittest.mock import patch

import pytest

from core.registration.batch_progress import group_progress_batch
from tests.operations.job_error_projection_support import challenged_job, client, projection
from webui.presentation.job_rows import _compact_job_for_list


@pytest.mark.parametrize("surface", ["batch", "log"])
def test_historical_protocol_otp_stage_reaches_job_api_without_mutation(surface, client):
    diagnostics = {"operation": "other", "failure_kind": "unknown", "failure_stage": "email_otp",
                   "exception_type": "Exception", "exception_chain": ["Exception"],
                   "profile_confirmed": False, "last_confirmed_stage": "auth_redirect"}
    row = challenged_job()
    row.update({
        "job_type": "registration", "debug_enabled": False, "progress_stage": "complete",
        "config_snapshot": {"registration_driver": "protocol_oss_2"},
        "error_message": ("request_unknown: protocol_failure_evidence_missing: "
                          "协议失败未保留足够请求证据，无法确认具体原因：Exception 诊断="
                          + json.dumps(diagnostics, ensure_ascii=False, separators=(",", ":"))),
    })
    row.pop("debug_capture_summary")
    row["batch_id"] = "protocol"
    original = deepcopy(row)
    if surface == "batch":
        payload = {
            "ok": True, "total": 1, "status_counts": {"active": 0},
            "batch": group_progress_batch([row]), "progress_batches": [],
        }
        with patch(
            "webui.routes.job_routes.queries.admin_repository.list_jobs", return_value=payload,
        ), patch("webui.routes.job_routes.common.operation_task_store.list_batches", return_value=[]):
            response = client.get("/api/jobs?view=batch", headers={"X-Auth-Code": "test-auth"})
        assert response.status_code == 200
        result, = response.get_json()["progress_batch"]["items"]
    else:
        result = projection(row, surface, client)
    assert result["error_info"]["code"] == "email_otp_evidence_missing"
    assert result["error_info"]["summary"] == "邮箱验证码阶段失败，未保留具体原因"
    assert result["error_info"]["reconcile_required"] is True
    for key in ("status", "retryable", "retry_action"):
        assert result[key] == original[key]
    assert original["error_message"].startswith(result["error_message"].rstrip("…"))
    # 路由可将展示结果附加到临时行；不得改变已有业务字段。
    for key in ("status", "error_message", "retryable", "retry_action"):
        assert row[key] == original[key]


@pytest.mark.parametrize("change", ["other_stage", "received", "other_operation", "bad_json", "prefix", "extra_text", "specific_cause", "specific_code"])
def test_historical_protocol_otp_projection_rejects_unrelated_evidence(change):
    from core.operations.errors import classify_task_error

    diagnostics = {"operation": "other", "failure_kind": "unknown", "failure_stage": "email_otp"}
    if change == "other_stage":
        diagnostics["failure_stage"] = "password"
    elif change == "received":
        diagnostics["otp_received"] = True
    elif change == "other_operation":
        diagnostics["operation"] = "otp_send"
    raw = ("request_unknown: protocol_failure_evidence_missing: 协议失败未保留足够请求证据，"
           "无法确认具体原因：Exception 诊断=" + json.dumps(diagnostics, ensure_ascii=False))
    if change == "bad_json":
        raw = raw[:-1] + ",}"
    elif change == "prefix":
        raw = "其他错误 " + raw
    elif change == "extra_text":
        raw += " 额外内容"
    summary = {"cause_code": "email_otp_mailbox_failed"} if change == "specific_cause" else None
    error_code = "email_resource_expired" if change == "specific_code" else ""
    info = classify_task_error(raw, task_type="registration", result_summary=summary, error_code=error_code)
    assert info["code"] != "email_otp_evidence_missing"


def accepted_resend_job():
    row = challenged_job()
    row.update({
        "progress_stage": "complete", "run_id": 17, "execution_id": "unit-execution",
        "error_message": ("otp_request_unconfirmed: 验证码请求缺少页面或网络确认；"
                          "不能断言服务端已经发信"),
        "debug_capture_summary": {
            "job_id": 992, "run_id": 17, "execution_id": "unit-execution", "capture_mode": "full",
            "failure_stage": "email_otp", "error_info": {
                "code": "email_otp_no_mail", "cause_code": "email_otp_no_mail",
                "otp_request_accepted": True, "summary": "不可直接信任的正文", "private_extra": "private-value",
            },
        },
    })
    return row


@pytest.mark.parametrize("surface", ["card", "log"])
def test_current_accepted_resend_refines_no_mail_display_without_changing_retry(surface, client):
    row = accepted_resend_job()
    original = deepcopy(row)
    baseline = deepcopy(row)
    baseline.pop("debug_capture_summary")
    original_projection = projection(baseline, surface, client)
    result = projection(row, surface, client)
    info = result["error_info"]
    assert info["code"] == "email_otp_no_mail"
    assert info["cause_code"] == "email_otp_no_mail"
    assert info["display_code"] == "MAIL-OTP-005"
    assert info["summary"] == "等待窗口内未取得符合条件的验证码"
    assert info["otp_request_accepted"] is True
    assert "private_extra" not in info
    for key in ("status", "error_message", "request_unknown", "retryable", "retry_action"):
        assert (key in result) == (key in original_projection)
        assert result.get(key) == original_projection.get(key)
    assert row == original


def test_actual_capture_summary_reaches_job_card_after_delayed_resend_acceptance():
    from tests.registration.test_registration_otp_delivery_diagnostics import Capture

    capture = Capture(id=992)
    capture.request()
    capture.response()
    assert capture.classify()["code"] == "email_otp_no_mail"
    row = accepted_resend_job()
    row["debug_capture_summary"] = capture.session.summary()
    assert _compact_job_for_list(row, include_progress=False)["error_info"]["code"] == "email_otp_no_mail"


@pytest.mark.parametrize("change", [
    "other_job", "other_run", "other_execution", "other_stage", "other_driver", "no_debug",
    "failure_only", "missing_acceptance", "missing_cause", "success", "other_failure",
])
def test_obsolete_or_unaccepted_resend_cannot_replace_job_failure(change):
    row = accepted_resend_job()
    summary = row["debug_capture_summary"]
    if change == "other_job":
        summary["job_id"] = 993
    elif change == "other_run":
        summary["run_id"] = 18
    elif change == "other_execution":
        summary["execution_id"] = "other-execution"
    elif change == "other_stage":
        summary["failure_stage"] = "login_password"
    elif change == "other_driver":
        row["config_snapshot"]["registration_driver"] = "protocol_oss_2"
    elif change == "no_debug":
        row["debug_enabled"] = False
    elif change == "failure_only":
        summary["capture_mode"] = "failure_only"
    elif change == "missing_acceptance":
        summary["error_info"].pop("otp_request_accepted")
    elif change == "missing_cause":
        summary["error_info"].pop("cause_code")
    elif change == "success":
        row["status"] = "success"
    else:
        row["error_message"] = "otp_request_unconfirmed: 原验证码提交仍未确认"
    assert _compact_job_for_list(row, include_progress=False)["error_info"]["code"] != "email_otp_no_mail"
