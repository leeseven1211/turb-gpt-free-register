"""注册终态诊断只采用受控的结构化证据。"""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from core.registration.route_recovery import RegistrationRouteFailure


@pytest.mark.parametrize(("driver", "facts", "reason", "step", "operation"), [
    ("roxy", {
        "cause_code": "auth_cloudflare_challenge",
        "cause_diagnostics": {"http_status": 403, "auth_endpoint": "nextauth_signin",
                              "response_kind": "cloudflare_challenge"},
    }, "auth_cloudflare_challenge", "authenticate", "email_submit"),
    ("roxy", {"cause_code": "otp_network_name_not_resolved", "error_code": "otp_page_network_error"},
     "otp_network_name_not_resolved", "authenticate", None),
    ("protocol_oss_2", {
        "registration_diagnostics": {"failure_kind": "transport_error", "operation": "otp_validate",
                                     "failure_stage": "email_otp", "last_confirmed_stage": "password",
                                     "otp_received": True, "exception_type": "ReadTimeout"},
    }, "protocol_post_otp_transport_failed", "authenticate", "otp_validate"),
    ("protocol_oss_2", {
        "registration_diagnostics": {"failure_kind": "unknown", "operation": "other", "failure_stage": "email_otp"},
    }, "protocol_failure_evidence_missing", None, None),
    ("sentinel_rs", {
        "cause_code": "sentinel_rs_otp_timeout",
        "registration_diagnostics": {"failure_kind": "no_mail", "operation": "mailbox_wait",
                                     "failure_stage": "email_otp", "otp_received": False},
    }, "sentinel_rs_otp_timeout", "authenticate", "mailbox_wait"),
    ("sentinel_rs", {"cause_code": "sentinel_rs_binary_unavailable"},
     "sentinel_rs_binary_unavailable", None, None),
])
def test_typed_driver_result_is_adapted_without_touching_old_result(driver, facts, reason, step, operation):
    from core.operations.diagnostics.adapters.registration import registration_observation

    result = {**facts, "success": False, "error": "原资格判断使用的错误", "access_token": "private-token"}
    before = deepcopy(result)
    diagnostic = registration_observation(result, status="failed", driver=driver, route_attempt_no=2)
    problem = diagnostic["primary"]
    assert problem["reason_code"] == reason
    assert (problem["location"] or {}).get("step_id") == step
    assert (problem["location"] or {}).get("operation") == operation
    if operation:
        assert problem["location"]["route_attempt_no"] == 2
    if operation == "otp_validate":
        assert diagnostic["last_success"]["stage"] == "password"
    assert "private-token" not in repr(diagnostic)
    assert "原资格判断使用的错误" not in repr(diagnostic)
    assert result == before


@pytest.mark.parametrize(("raw", "reason", "category"), [
    ("registration_failed: warmup 失败：4 次都没拿到 chatgpt.com 的 oai-did cookie"
     "（最后错误: HTTP 403: <html>）：Rust 内核注册进程失败：SentinelRsFailed",
     "auth_cloudflare_challenge", "authentication"),
    ("registration_failed: warmup 失败：4 次都没拿到 chatgpt.com 的 oai-did cookie"
     "（最后错误: 请求失败: GET https://chatgpt.com/api/auth/csrf）："
     "Rust 内核注册进程失败：SentinelRsFailed",
     "protocol_auth_transport_failed", "transport"),
    ("registration_failed: 第 1 跳请求失败: https://auth.openai.com/oauth/authorize:"
     " 请求失败：Rust 内核注册进程失败：SentinelRsFailed",
     "protocol_auth_transport_failed", "transport"),
    ("获取 sentinel challenge 失败（flow=email_otp）: sentinel/req 请求失败:"
     " 请求失败：Rust 内核注册进程失败：SentinelRsFailed",
     "protocol_auth_transport_failed", "transport"),
    ("email-otp/validate 失败: HTTP 401 body={：Rust 内核注册进程失败：SentinelRsFailed"
     " 内核诊断=... Wrong code. Please check it and try again.",
     "email_otp_code_rejected", "authentication"),
    ("registration_failed: Rust 内核未写回可核验的账号结果：SentinelRsResultInvalid；"
     "status=registered_no_token",
     "protocol_session_incomplete", "authentication"),
])
def test_sentinel_rs_generic_kernel_failure_is_refined_from_saved_error(raw, reason, category):
    from core.operations.diagnostics.adapters.registration import registration_observation

    result = {"cause_code": "sentinel_rs_registration_failed", "error": raw, "success": False}
    diagnostic = registration_observation(result, status="failed", driver="sentinel_rs")
    primary = diagnostic["primary"]
    assert primary["reason_code"] == reason
    assert primary["category"] == category


def test_route_response_does_not_confirm_submission_or_business_outcome():
    from core.operations.diagnostics.adapters.registration import registration_observation

    result = {
        "request_unknown": True, "cause_code": "registration_failed",
        "route_failure": RegistrationRouteFailure(operation="password_verify", http_status=403,
                                                  response_received=True, replay_safe=False),
    }
    diagnostic = registration_observation(result, status="failed", driver="roxy")
    assert diagnostic["primary"]["reason_code"] == "protocol_auth_http_failed"
    assert diagnostic["primary"]["evidence"]["http_status"] == 403
    action, = diagnostic["actions"]
    assert action["operation"] == "password_verify"
    assert action["response"] == "received"
    assert action["submission"] == "unobserved"
    assert action["business_result"] == "unconfirmed"


def test_current_password_not_submitted_is_independent_of_prior_unknown():
    from core.operations.diagnostics.adapters.registration import registration_observation

    result = {"request_unknown": True, "error_code": "password_reset_required",
              "current_password_not_submitted": True}
    diagnostic = registration_observation(result, status="failed", driver="roxy")
    action, = diagnostic["actions"]
    assert action["operation"] == "password_submit"
    assert action["submission"] == "not_submitted"
    assert action["response"] == "not_applicable"
    assert "submitted" != action["submission"]


def test_selected_success_does_not_inherit_an_old_route_failure():
    from core.operations.diagnostics.adapters.registration import registration_observation

    result = {"success": True, "postprocess_success": True, "cause_code": "otp_network_connection_reset",
              "route_failure": RegistrationRouteFailure(operation="otp_validate", transport_kind="connection")}
    diagnostic = registration_observation(result, status="success", driver="roxy")
    assert diagnostic["primary"] is None
    assert not diagnostic["issues"]
    assert not diagnostic["actions"]


def test_partial_rust_keeps_2fa_failure_alongside_saved_registration():
    from core.operations.diagnostics.adapters.registration import registration_observation

    result = {"success": True, "core_persisted": True, "postprocess_success": False,
              "cause_code": "sentinel_rs_twofa_failed"}
    diagnostic = registration_observation(result, status="partial_success", driver="sentinel_rs")
    assert diagnostic["primary"]["reason_code"] == "sentinel_rs_twofa_failed"
    assert diagnostic["primary"]["location"]["step_id"] == "set_twofa"
    assert all(action["business_result"] != "confirmed_failure" for action in diagnostic["actions"])


def test_terminal_worker_saves_only_narrow_evidence_after_legacy_projection(monkeypatch):
    from core import operation_task_store
    from core.registration import service
    from core.storage import registration

    trace = []
    identity = {"id": 12, "job_id": 99, "attempt_id": 20, "execution_id": "driver-execution", "status": "failed"}
    result = {"cause_code": "sentinel_rs_binary_unavailable", "error": "原错误正文", "access_token": "private-test"}
    monkeypatch.setattr(service, "_THREAD_CTX", SimpleNamespace(job_id=99, run_id=12, attempt_id=20))

    def finish(run_id, **kwargs):
        trace.append(("registration_finish", run_id, kwargs))
        return {**identity, "result_summary": kwargs["result_summary"]}

    def refresh(job_id, *, diagnostic, expected_registration_run):
        trace.append(("narrow", job_id, diagnostic, expected_registration_run))

    monkeypatch.setattr(registration, "finish_run", finish)
    monkeypatch.setattr(operation_task_store, "sync_registration_job", lambda job_id: trace.append(("sync", job_id)))
    monkeypatch.setattr(operation_task_store, "refresh_registration_diagnostic", refresh)

    service._finish_registration_run("failed", error_message=result["error"], result_summary={"job_id": 99},
                                     diagnostic_result=result, diagnostic_driver="sentinel_rs")

    assert [(call[0], call[1]) for call in trace] == [("registration_finish", 12), ("sync", 99), ("narrow", 99)]
    finish_kwargs = trace[0][2]
    assert finish_kwargs["status"] == "failed"
    assert finish_kwargs["error_message"] == "原错误正文"
    assert finish_kwargs["result_summary"]["job_id"] == 99
    marker = finish_kwargs["result_summary"]["registration_diagnostic_source"]
    assert marker["driver"] == "sentinel_rs"
    assert trace[2][3] == {**identity, "source": marker, "result_summary": finish_kwargs["result_summary"]}
    assert trace[2][2]["primary"]["reason_code"] == "sentinel_rs_binary_unavailable"
    assert "private-test" not in repr(trace)


def test_explicit_registration_rate_limit_refines_generic_http_error():
    from core.operations.diagnostics.adapters.registration import registration_observation

    result = {
        "cause_code": "protocol_auth_http_failed",
        "registration_diagnostics": {"operation": "otp_validate", "failure_stage": "email_otp",
                                     "failure_kind": "http_error", "http_status": 429},
    }
    diagnostic = registration_observation(result, status="failed", driver="protocol_oss_2")
    assert diagnostic["primary"]["reason_code"] == "http_rate_limited"
    assert diagnostic["primary"]["evidence"]["http_status"] == 429
    assert diagnostic["actions"][0]["submission"] == "unobserved"


def test_partial_registration_preserves_core_write_and_independent_postprocess_errors():
    from core.operations.diagnostics.adapters.registration import registration_observation

    result = {
        "success": True, "core_persisted": True, "postprocess_success": False,
        "codex": {"status": "failed", "error_code": "identity_mismatch"},
        "plan_check": {"status": "failed", "error_code": "plan_http_rate_limited"},
        "twofa": {"status": "success", "ok": True},
    }
    diagnostic = registration_observation(result, status="partial_success", driver="roxy")

    problems = [diagnostic["primary"], *diagnostic["issues"]]
    assert [(item["reason_code"], item["location"]["step_id"]) for item in problems] == [
        ("identity_mismatch", "codex"), ("plan_http_rate_limited", "plan_check"),
    ]
    saved, = diagnostic["actions"]
    assert saved["operation"] == "registration_core_save"
    assert saved["local_result"] == "saved"
    assert saved["business_result"] == "not_applicable"


def test_registration_completion_separates_parent_boundary_from_failed_child():
    from core.operations.diagnostics.adapters.registration import completion_observation

    child = {"id": 41, "run_id": 42, "status": "failed", "error_code": "internal.storage"}
    observation = completion_observation(child, status="partial_success", completed=False)
    assert observation["primary"]["reason_code"] == "registration_completion_incomplete"
    assert observation["related_causes"][0]["reason_code"] == "internal.storage"
    assert observation["related_causes"][0]["task_id"] == "41"
    assert observation["related_causes"][0]["run_id"] == "42"
    assert observation["related_causes"][0]["evidence_ref"]["kind"] == "run_result"
    assert completion_observation(child, status="waiting", completed=False) is None
    unbound = completion_observation(None, status="partial_success", completed=False)
    assert unbound["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert not unbound["related_causes"]


@pytest.mark.parametrize("field", ["cause_code", "error_code"])
def test_unregistered_registration_code_is_retained_as_a_diagnostic_gap(field):
    from core.operations.diagnostics.adapters.registration import registration_observation

    diagnostic = registration_observation({field: "future_registration_reason"}, status="failed")
    assert diagnostic["primary"]["reason_code"] == "future_registration_reason"
    assert diagnostic["primary"]["resolution"] == "missing"
    assert diagnostic["primary"]["location"] is None


def test_cf_proxy_verification_result_has_its_own_reason():
    from core.operations.diagnostics.adapters.registration import registration_observation
    from core.registration.service import _cf_proxy_new_ip_unverified_result

    result = _cf_proxy_new_ip_unverified_result(
        {"cause_code": "auth_cloudflare_challenge", "registration_diagnostics": {
            "operation": "preauth", "failure_kind": "http_error", "failure_stage": "auth_redirect", "http_status": 403,
        }, "route_failure": RegistrationRouteFailure(operation="preauth", http_status=403, response_received=True)},
        previous_ip_present=True,
        new_ip_present=True, repeated_ip=True,
    )
    diagnostic = registration_observation(result, status="failed", driver="roxy")
    assert diagnostic["primary"]["reason_code"] == "cf_proxy_new_ip_unverified"
    assert diagnostic["primary"]["category"] == "transport"
    assert diagnostic["primary"]["resolution"] == "identified"
    assert diagnostic["primary"]["location"]["stage"] == "network"
    assert "http_status" not in diagnostic["primary"]["evidence"]
    assert not diagnostic["actions"]


@pytest.mark.parametrize("mode,reason,status", [
    ("missing", "registration_resume_source_missing", "failed"),
    ("exception", "registration_resume_dispatch_failed", "failed"),
    ("rejected", "future_dispatch_rejection", "failed"),
    ("accepted", "registration_resume_handoff_pending", "partial_success"),
])
def test_legacy_resume_wrapper_records_its_own_dispatch_boundary(mode, reason, status, monkeypatch):
    from core.accounts import operation_handlers
    from core.registration import service
    from tests.accounts.test_completion_execution_boundaries import execution_context

    context = execution_context(data={} if mode == "missing" else {"source_job_id": 91})
    context.task_type = "registration_resume"
    calls = []

    def retry(job_id):
        calls.append(job_id)
        if mode == "exception":
            raise RuntimeError("合成原异常正文")
        if mode == "rejected":
            return {"ok": False, "error": "原入队拒绝", "error_code": reason}
        return {"ok": True, "job": {"id": 92}, "created": True, "reused": False}

    monkeypatch.setattr(service, "retry_job", retry)
    result = operation_handlers.handle_native_registration_resume(context)
    assert result.status == status
    assert calls == ([] if mode == "missing" else [91])
    assert context.report.call_count == (0 if mode == "missing" else 1)
    assert context.finish.call_count == 1
    assert result.diagnostic is not None
    assert result.diagnostic["primary"]["reason_code"] == reason
    assert "合成原异常正文" not in repr(result.diagnostic)
    if mode == "accepted":
        assert dict(result.summary) == {"source_job_id": 91, "job_id": 92, "created": True,
                                       "reused": False, "child_result_authoritative": True}
        assert result.diagnostic["primary"]["kind"] == "blocked"
        assert result.diagnostic["aggregate"]["counts"]["pending"] == 1
        assert result.diagnostic["aggregate"]["detail_ref"] is None
        assert not result.diagnostic.get("related_causes")
    elif mode == "exception":
        assert result.error == "继续注册任务入队异常：RuntimeError"
        assert result.diagnostic["primary"]["evidence"]["exception_type"] == "RuntimeError"
    elif mode == "rejected":
        assert result.error == "原入队拒绝"
        assert result.diagnostic["primary"]["resolution"] == "missing"
