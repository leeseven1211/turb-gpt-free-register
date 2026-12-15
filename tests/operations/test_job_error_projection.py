"""任务错误展示只细化同一 Roxy 调试任务已保存的认证挑战。"""
from copy import deepcopy

import pytest

from tests.operations.job_error_projection_support import RAW_ERROR, challenged_job, client, projection
from webui.presentation.job_rows import _compact_job_for_list


@pytest.mark.parametrize("surface", ["card", "log"])
@pytest.mark.parametrize("raw,code,display_code,unknown", [
    (
        "registration_failed: RuntimeError: 浏览器导航失败：path=-",
        "browser_auth_navigation_failed", "NET-AUTH-NAVIGATION", False,
    ),
    (
        "request_unknown: _EmailSubmissionUnknown: email_submit_unconfirmed: "
        "当前认证入口尚未进入下一步，交回服务层检查线路; "
        "auth_cloudflare_challenge: 认证入口请求返回 HTTP 403，Cloudflare 挑战阻断邮箱入口",
        "auth_cloudflare_challenge", "OA-AUTH-CF-CHALLENGE", True,
    ),
])
def test_generated_navigation_and_cloudflare_causes_preserve_job_fields(surface, raw, code, display_code, unknown, client):
    row = challenged_job()
    row.pop("debug_capture_summary")
    row.update(debug_enabled=False, progress_stage="complete", error_message=raw,
               error_code="request_unknown" if unknown else "registration_failed", request_unknown=unknown)
    original = deepcopy(row)
    result = projection(row, surface, client)
    assert result["error_info"]["code"] == code
    assert result["error_info"]["display_code"] == display_code
    assert bool(result["error_info"].get("reconcile_required")) is unknown
    assert result["status"] == original["status"]
    assert result["error_message"] == original["error_message"]
    assert result["retryable"] == original["retryable"]
    assert result["retry_action"] == original["retry_action"]
    assert row == original


@pytest.mark.parametrize("surface", ["card", "log"])
@pytest.mark.parametrize("job_type", ["registration", "registration_resume"])
def test_password_prepare_failure_is_classified_without_changing_retry(surface, job_type, client):
    row = challenged_job()
    row.update(
        job_type=job_type, progress_stage="complete", request_unknown=False,
        error_code="registration_failed",
        error_message=("registration_failed: RuntimeError: password_form_not_ready: "
                       "密码表单在提交前未就绪，尚未提交密码：password_value_changed；"
                       "path=/log-in/password inputs=3 buttons=3 text_length=155"),
    )
    row.pop("debug_capture_summary")
    original = deepcopy(row)
    result = projection(row, surface, client)
    assert result["error_info"]["code"] == "roxy_password_prepare_timeout"
    assert result["error_info"]["display_code"] == "AUTH-PWD-PREPARE"
    assert result["error_info"]["summary"] == "密码表单准备超时"
    assert not result["error_info"].get("reconcile_required", False)
    assert result["retryable"] is True
    assert result["retry_action"] == "registration_resume"
    assert result["error_message"] == original["error_message"]
    assert row == original


@pytest.mark.parametrize("surface", ["card", "log"])
@pytest.mark.parametrize("job_type", ["registration", "registration_resume"])
@pytest.mark.parametrize("terminal_stage", ["auth_redirect", "complete"])
def test_saved_current_roxy_challenge_reaches_card_and_log_without_changing_unknown(surface, job_type, terminal_stage, client):
    row = challenged_job()
    row["job_type"] = job_type
    row["progress_stage"] = terminal_stage
    original = deepcopy(row)
    result = projection(row, surface, client)
    info = result["error_info"]
    assert info["code"] == "auth_cloudflare_challenge"
    assert info["display_code"] == "OA-AUTH-CF-CHALLENGE"
    assert info["stage"] == "auth_redirect"
    assert info["summary"] == "认证请求被 Cloudflare 挑战阻断"
    assert info["reconcile_required"] is True
    assert info["retryability"] == "manual_only"
    assert info["remote_state_impact"] == "unknown"
    assert info["next_action"] == "manual_reconcile"
    assert "private_extra" not in info
    assert result["error_message"] == RAW_ERROR
    assert result["status"] == "failed"
    assert result["retryable"] is True
    assert result["retry_action"] == "registration_resume"
    assert row == original


@pytest.mark.parametrize("surface", ["card", "log"])
@pytest.mark.parametrize("change", [
    "no_summary", "other_job", "missing_job_id", "invalid_job_id", "other_driver", "missing_driver", "other_type",
    "not_debug", "failure_only", "other_stage", "other_summary_stage", "ordinary_403", "rum",
    "missing_cause", "completed_success", "specific_password_error",
])
def test_untrusted_or_obsolete_summary_cannot_replace_original_job_error(surface, change, client):
    row = challenged_job()
    expected = "email_submit_unconfirmed"
    summary = row["debug_capture_summary"]
    if change == "no_summary":
        row.pop("debug_capture_summary")
    elif change == "other_job":
        summary["job_id"] = 993
    elif change == "missing_job_id":
        summary.pop("job_id")
    elif change == "invalid_job_id":
        row["id"] = 1
        summary["job_id"] = True
    elif change == "other_driver":
        row["config_snapshot"]["registration_driver"] = "roxy_oss"
    elif change == "missing_driver":
        row["config_snapshot"] = {}
    elif change == "other_type":
        row["job_type"] = "twofa_retry"
    elif change == "not_debug":
        row["debug_enabled"] = False
    elif change == "failure_only":
        summary["capture_mode"] = "failure_only"
    elif change == "other_stage":
        row["progress_stage"] = "profile"
    elif change == "other_summary_stage":
        summary["failure_stage"] = "submit_email"
    elif change in {"ordinary_403", "rum"}:
        summary["error_info"] = {"code": "email_submit_unconfirmed", "cause_code": "email_submit_unconfirmed"}
    elif change == "missing_cause":
        summary["error_info"].pop("cause_code")
    elif change == "completed_success":
        row["status"] = "success"
    else:
        row["error_message"] = "_PasswordTransitionTimeout: request_unknown: 密码结果未确认"
        expected = "password_result_unknown"
    assert projection(row, surface, client)["error_info"]["code"] == expected


@pytest.mark.parametrize("surface", ["card", "log"])
@pytest.mark.parametrize("capture_mode,summary_key", [
    ("full", "debug_capture_summary"), ("failure_only", "failure_diagnostics_summary"),
])
def test_current_password_reset_diagnosis_reaches_job_display_without_changing_job(surface, capture_mode, summary_key, client):
    row = challenged_job()
    row.pop("debug_capture_summary")
    row.update({
        "debug_enabled": capture_mode == "full", "progress_stage": "complete",
        "error_message": "password_page_error: PasswordPageError: 密码登录页显示错误，具体原因未识别",
        summary_key: {"job_id": 992, "capture_mode": capture_mode, "failure_stage": "login_password",
                      "error_info": {"code": "password_change_required", "cause_code": "password_change_required",
                                     "summary": "不直接信任此文案"}},
    })
    original = deepcopy(row)
    result = projection(row, surface, client)
    assert result["error_info"]["code"] == "password_change_required"
    assert result["error_info"]["display_code"] == "AUTH-PWD-RESET"
    assert result["error_info"]["summary"] == "OpenAI 要求修改密码后重新登录"
    assert result["error_info"]["stage"] == "login_password"
    assert result["error_message"] == original["error_message"]
    assert result["status"] == "failed"
    assert result["retryable"] is True
    assert row == original


@pytest.mark.parametrize("change", ["other_job", "other_stage", "other_driver", "success", "specific_failure", "missing_cause"])
def test_obsolete_password_reset_diagnosis_cannot_replace_job_error(change):
    row = challenged_job()
    row.update({"progress_stage": "complete", "error_message": "password_page_error: PasswordPageError: 密码登录页显示错误，具体原因未识别"})
    summary = row["debug_capture_summary"]
    summary.update({"failure_stage": "login_password", "error_info": {
        "code": "password_change_required", "cause_code": "password_change_required",
    }})
    expected = "password_page_error"
    if change == "other_job":
        summary["job_id"] = 993
    elif change == "other_stage":
        summary["failure_stage"] = "email_otp"
    elif change == "other_driver":
        row["config_snapshot"]["registration_driver"] = "protocol_oss_2"
    elif change == "success":
        row["status"] = "success"
    elif change == "missing_cause":
        summary["error_info"].pop("cause_code")
    else:
        row["error_message"] = "password_rejected"
        expected = "password_rejected"
    assert _compact_job_for_list(row, include_progress=False)["error_info"]["code"] == expected


def test_ready_generic_sentinel_diagnostic_is_display_refined_from_saved_error():
    row = {
        "id": 30919, "status": "failed", "job_type": "registration",
        "config_snapshot": {"registration_driver": "sentinel_rs"},
        "progress_stage": "authenticate",
        "error_message": (
            "registration_failed: warmup 失败：4 次都没拿到 chatgpt.com 的 oai-did cookie"
            "（最后错误: HTTP 403: <html>）：Rust 内核注册进程失败：SentinelRsFailed"
        ),
        "error_code": "sentinel_rs_registration_failed",
        "diagnostic_state": "ready",
        "diagnostic": {
            "primary": {"reason_code": "sentinel_rs_registration_failed",
                        "category": "local_runtime", "resolution": "coarse"},
            "issues": [], "actions": [],
        },
    }
    compact = _compact_job_for_list(row, include_progress=False, public_status=True)
    assert compact["error_info"]["code"] == "auth_cloudflare_challenge"
    assert compact["diagnostic"]["primary"]["reason_code"] == "auth_cloudflare_challenge"
    assert compact["diagnostic"]["primary"]["category"] == "authentication"
    # 只改投影，不修改来源行
    assert row["diagnostic"]["primary"]["reason_code"] == "sentinel_rs_registration_failed"


def test_ready_otp_timeout_diagnostic_uses_catalog_category():
    row = {
        "id": 30809, "status": "failed", "job_type": "registration",
        "config_snapshot": {"registration_driver": "protocol_oss_2"},
        "error_message": "email_otp_no_mail: 等待窗口内未取得符合条件的验证码",
        "error_code": "email_otp_no_mail", "diagnostic_state": "ready",
        "diagnostic": {
            "primary": {"reason_code": "email_otp_no_mail",
                        "category": "workflow", "resolution": "identified"},
            "issues": [], "actions": [],
        },
    }
    compact = _compact_job_for_list(row, include_progress=False, public_status=True)
    assert compact["diagnostic"]["primary"]["category"] == "resource"
    assert row["diagnostic"]["primary"]["category"] == "workflow"
