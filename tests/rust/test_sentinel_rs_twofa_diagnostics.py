"""Rust 注册诊断展示已确认的阶段、状态、已知错误码和过滤后的远端解释。"""

import pytest

from core.kernels.rust.sentinel_rs.registration_postprocess import (
    apply_native_twofa_failure,
    dispatch_checkpoint_prepare,
)


@pytest.mark.parametrize(("outcome", "expected"), [
    ({"http_status": 401, "activate_attempts": 0}, "enroll HTTP 401"),
    ({"error_kind": "auth_required401"}, "enroll HTTP 401"),
    ({"http_status": 401, "activate_attempts": 1}, "activate HTTP 401"),
    ({"http_status": 400, "activate_attempts": 2, "error_code": "invalid_code"}, "activate HTTP 400 code=invalid_code"),
    ({"error_kind": "transport_error", "activate_attempts": 1}, "activate 传输失败"),
    ({"error_kind": "checkpoint_failed"}, "检查点未通过"),
    ({"error_kind": "invalid_response", "activate_attempts": 0}, "enroll 响应"),
])
def test_twofa_diagnostic_preserves_stage_and_known_codes(outcome, expected):
    assert expected in apply_native_twofa_failure({"twofa": outcome})


@pytest.mark.parametrize(("status", "reason"), [
    (None, "传输失败"),
    (408, "HTTP 408（请求超时）"),
    (503, "HTTP 503"),
    (200, "HTTP 200，缺少明确的激活成功回执"),
    (204, "HTTP 204，缺少明确的激活成功回执"),
])
def test_activate_failure_only_reports_observed_reason(status, reason):
    event = {"error_kind": "activate_unknown", "http_status": status,
             "error": "PRIVATE", "error_code": "PRIVATE"}
    assert apply_native_twofa_failure({"twofa": event}) == f"2FA 未完成：MFA activate {reason}"


@pytest.mark.parametrize("status", [None, 403, "PRIVATE", {"value": "PRIVATE"}, True, 123456])
@pytest.mark.parametrize("code", ["PRIVATE", ["PRIVATE"]])
def test_twofa_diagnostic_drops_untrusted_fields(status, code):
    message = apply_native_twofa_failure({"twofa": {
        "http_status": status, "error_code": code, "error": "PRIVATE",
        "activate_attempts": "PRIVATE", "error_kind": "PRIVATE",
    }})
    assert "PRIVATE" not in message
    assert "123456" not in message
    assert ("HTTP" in message) is (status == 403)


@pytest.mark.parametrize("kind", ["totp", "password"])
def test_checkpoint_exception_does_not_reveal_original_message(caplog, kind):
    def rejected(*_):
        raise ValueError("PRIVATE")

    reply = dispatch_checkpoint_prepare({"kind": kind}, {f"persist_{kind}": rejected})
    assert reply["persisted"] is False
    assert "落库失败" in caplog.text
    assert "PRIVATE" not in caplog.text


@pytest.mark.parametrize(("kind", "status", "attempts", "detail"), [
    ("auth_required401", 401, 0, "Please sign in again."),
    ("activate_unknown", 503, 1, "Service unavailable. Try again later."),
    ("activate_unknown", 408, 1, "请求超时，请稍后重试。"),
    ("activate_rejected", 200, 1, "This factor is already enabled."),
    ("invalid_response", 200, 0, "Enrollment is not allowed."),
    ("http_error", 400, 1, "The verification code is invalid."),
    ("http_error", 400, 1, "Incorrect email or password."),
    ("http_error", 400, 1, "密码错误。"),
    ("http_error", 401, 1, "Token expired."),
    ("http_error", 400, 1, "Your code does not match."),
])
def test_http_detail_is_visible_with_the_real_status(kind, status, attempts, detail):
    outcome = {"error_kind": kind, "http_status": status, "activate_attempts": attempts,
               "error_detail": detail, "error": "PRIVATE"}
    reason = apply_native_twofa_failure({"twofa": outcome})
    assert f"HTTP {status}" in reason
    assert reason.endswith(f"，远端说明={detail}")
    assert "PRIVATE" not in reason


@pytest.mark.parametrize("detail", [
    "Bearer access", "auth token: abc", "TOTP secret", "name@example.test", "https://host.test",
    "Cookie: test", "OTP 123456", "请检查 123 456", "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ",
    "value ABCDEFGHJKLMNPQR", "Bad\nrequest", "body=x", "error [8/10]", "换行\u2028测试",
    "用户：<script>", "a.b.c", "Invalid " + "x" * 24, "问题" * 100, "sensitive aBcDefGh",
    "registration_identity_verification_required", "落地判定为已有账号", "订单结果待核验",
    "127.0.0.1", "session-id: abc", "unknown.", ["unknown"], {"message": "raw"}, None,
    "Token : abcdefghijklmnop", "Token：abcdefghijklmnop", "Authorization : Basic abcdefghijklmnop",
    "ABCD EFGH IJKL MNOP", "abcd efgh ijkl mnop", "密码错误：abcdef", "Incorrect password abc",
])
def test_remote_explanation_is_checked_again_at_process_boundary(detail):
    outcome = {"http_status": 403, "error_detail": detail, "error": "PRIVATE"}
    assert apply_native_twofa_failure({"twofa": outcome}) == "2FA 未完成：MFA enroll HTTP 403"


def test_no_response_does_not_report_a_remote_explanation():
    outcome = {"error_kind": "activate_unknown", "http_status": None, "error_detail": "Request denied."}
    assert apply_native_twofa_failure({"twofa": outcome}) == "2FA 未完成：MFA activate 传输失败"


@pytest.mark.parametrize("stage", [
    "authenticate", "auth_redirect", "login_password", "email_otp", "profile", "plan_check", "twofa",
])
def test_registration_progress_exposes_explanation_in_stage_history(stage):
    from core.kernels.rust.sentinel_rs.remote_error import progress_failure
    from core.operations.progress import build_progress_snapshot
    from tests.operations.support_task_progress import _event, _run

    if stage == "twofa":
        message = apply_native_twofa_failure({"twofa": {
            "http_status": 503, "error_kind": "activate_unknown", "error_detail": "Service unavailable.",
        }})
    else:
        message = progress_failure(stage, "HTTP 503，远端说明=Service unavailable.")
    events = [_event(1, stage, "running"), _event(2, stage, "failed", message=message)]
    result = build_progress_snapshot(1, 2, "registration", _run("failed", progress_stage=stage), events)
    assert any(
        item.get("message") == message and "远端说明=Service unavailable." in message
        for step in result["main_steps"] for item in step["attempts"]
    )
