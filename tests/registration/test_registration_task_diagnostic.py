"""注册与维护诊断只采用当前终态的结构化证据。"""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from core.maintenance import sentinel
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


@pytest.mark.parametrize(("mode", "expected_status", "expected_trace", "expected_reason", "operation"), [
    ("config", "failed", [("preflight", "failed")],
     "maintenance_cache_changed", "sentinel_maintenance_preflight"),
    ("busy", "deferred", ["checkpoint", "lease", "maintenance_cache_busy"], None, None),
    ("paused", "deferred", ["runtime_execution_paused"], None, None),
    ("download", "failed", ["checkpoint", "lease", "checkpoint", ("preflight", "success"),
                            ("sentinel_check", "running"), "run", "close", ("sentinel_check", "failed")],
     "download_timeout", "sentinel_resource_download"),
    ("shape", "failed", ["checkpoint", "lease", "checkpoint", ("preflight", "success"),
                         ("sentinel_check", "running"), "run", "close", ("sentinel_check", "failed")],
     "sdk_marker_missing", "sentinel_resource_validate"),
    ("cache_save", "success", ["checkpoint", "lease", "checkpoint", ("preflight", "success"),
                               ("sentinel_check", "running"), "run", "close", ("sentinel_check", "success")],
     "cache_io_failed", "sentinel_cache_write"),
])
def test_sentinel_keeps_checkpoint_report_and_lease_order(mode, expected_status, expected_trace,
                                                        expected_reason, operation, monkeypatch):
    from contextlib import nullcontext

    trace = []
    reason = {"download": "download_timeout", "shape": "sdk_marker_missing", "cache_save": "cache_io_failed"}.get(mode)

    def acquire(*, create):
        assert create is True
        trace.append("lease")
        return None if mode == "busy" else SimpleNamespace(close=lambda: trace.append("close"))

    def run(lease):
        trace.append("run")
        lease.close()
        return sentinel.AssetCheck("failed", reason) if mode in {"download", "shape"} else sentinel.AssetCheck("refreshed")

    service = SimpleNamespace(_mutex=nullcontext(), _lease=acquire, _run_check=run,
                              _summary=lambda *, running: {"error_code": reason})
    monkeypatch.setattr(sentinel, "_cache_key", lambda current: "different" if mode == "config" else "original")
    monkeypatch.setattr(sentinel, "_execution_allowed", lambda: mode != "paused")
    monkeypatch.setattr(sentinel, "get_service", lambda: service)
    context = SimpleNamespace(
        run={"data": {"cache_key": "original"}}, run_id=7, task_id=3,
        report=lambda *, stage, state, message: trace.append((stage, state)),
        checkpoint=lambda: trace.append("checkpoint"),
        defer=lambda *, delay_seconds, reason: trace.append(reason) or SimpleNamespace(status="deferred"),
    )

    result = sentinel._handle_check(context)

    assert trace == expected_trace
    assert result.status == expected_status
    if expected_reason:
        problem = result.diagnostic["issues"][0] if mode == "cache_save" else result.diagnostic["primary"]
        assert problem["reason_code"] == expected_reason
        assert problem["location"]["operation"] == operation
    else:
        assert getattr(result, "diagnostic", None) is None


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


def test_previous_or_different_route_is_not_joined_to_current_request():
    from core.operations.diagnostics.adapters.registration import registration_observation

    prior = {"operation": "preauth", "http_status": 403, "response_received": True,
             "transport_kind": "", "replay_safe": True}
    result = {
        "cause_code": "account_create_invalid_state",
        "registration_diagnostics": {"operation": "profile_submit", "failure_stage": "profile", "http_status": 409,
                                     "failure_kind": "http_error", "auth_error": {"code": "invalid_state"}},
        "route_failure": prior,
        "registration_recovery_audit": [{"route_failure": prior}],
    }
    diagnostic = registration_observation(result, status="failed", driver="protocol_oss_2", route_attempt_no=2)
    problem = diagnostic["primary"]
    assert problem["reason_code"] == "account_create_invalid_state"
    assert problem["location"]["operation"] == "profile_submit"
    assert problem["evidence"]["http_status"] == 409
    assert diagnostic["related_causes"][0]["reason_code"] == "protocol_auth_http_failed"


def test_only_explicit_typed_route_confirms_no_response():
    from core.operations.diagnostics.adapters.registration import registration_observation

    inferred = {
        "registration_diagnostics": {"operation": "otp_validate", "failure_stage": "email_otp",
                                     "failure_kind": "transport_error", "exception_type": "ReadTimeout"},
    }
    first = registration_observation(inferred, status="failed", driver="protocol_oss_2")
    assert not first["actions"]
    assert first["primary"]["evidence"]["transport_kind"] == "timeout"
    confirmed = {**inferred, "route_failure": RegistrationRouteFailure("otp_validate", transport_kind="timeout")}
    second = registration_observation(confirmed, status="failed", driver="protocol_oss_2")
    assert second["actions"][0]["response"] == "not_received"
    assert second["actions"][0]["submission"] == "unobserved"


def test_legacy_interrupted_cli_remains_interrupted_with_a_known_dependency_cause():
    from core.operations.diagnostics.adapters.registration import registration_observation

    error = ModuleNotFoundError("合成私有模块路径不能进入诊断")
    result = registration_observation(None, status="interrupted", driver="protocol_oss_2", error=error)
    assert result["primary"]["reason_code"] == "python_module_missing"
    assert result["primary"]["evidence"]["exception_type"] == "ModuleNotFoundError"
    assert "合成私有模块路径" not in repr(result)


def test_bad_optional_route_evidence_does_not_break_valid_current_reason():
    from core.operations.diagnostics.adapters.registration import registration_observation

    raw = {"operation": "preauth", "http_status": None, "response_received": False,
           "transport_kind": ["private-value"], "replay_safe": True}
    diagnostic = registration_observation(
        {"cause_code": "sentinel_rs_binary_unavailable", "route_failure": raw,
         "registration_recovery_audit": [{"route_failure": {"operation": ["bad"]}}, {"route_failure": raw}]},
        status="failed", driver="sentinel_rs",
    )
    assert diagnostic["primary"]["reason_code"] == "sentinel_rs_binary_unavailable"
    assert not diagnostic["related_causes"]
    assert "private-value" not in repr(diagnostic)


def test_historical_observation_keeps_same_job_attempt_and_driver_execution_namespaces():
    from core.operations.diagnostics.adapters.registration import historical_observation

    operation = {
        "source_system": "registration_jobs", "source_id": "99", "status": "failed",
        "execution_id": "job-uuid", "registration_execution_id": "worker-execution", "attempt_id": 21,
    }
    origin = {
        "job_id": 99, "attempt_id": 21, "status": "failed", "execution_id": "worker-execution",
        "result_summary": {
            "registration_diagnostic_source": {"version": 1, "driver": "protocol_oss_2"},
            "registration_diagnostics": {
                "operation": "otp_validate", "failure_stage": "email_otp", "last_confirmed_stage": "password",
                "failure_kind": "transport_error", "otp_received": True,
            },
        },
    }
    selected = historical_observation({**operation, "registration_source": origin})
    assert selected["primary"]["reason_code"] == "protocol_post_otp_transport_failed"
    assert selected["last_success"]["stage"] == "password"
    assert "scope" not in selected
    for change in ({"job_id": 100}, {"attempt_id": 22}, {"execution_id": "another-execution"}):
        assert historical_observation({**operation, "registration_source": {**origin, **change}}) is None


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


def test_historical_sentinel_retains_preflight_and_resource_steps():
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"task_type": "sentinel_maintenance_check", "status": "failed"}
    for code, stage in (("maintenance_cache_changed", "preflight"), ("download_timeout", "sentinel_check")):
        diagnostic = adapt_historical_diagnostic({**run, "result_summary": {"error_code": code}})
        assert diagnostic["primary"]["reason_code"] == code
        assert diagnostic["primary"]["location"]["step_id"] == stage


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


@pytest.mark.parametrize("container", [None, "registration_diagnostics", "route_failure", "cause_diagnostics"])
@pytest.mark.parametrize("identity", [
    {"run_id": 999}, {"scope": {"execution_id": "foreign"}}, {"scope": {"attempt_id": 999}},
    {"relation": "historical"}, {"scope": {"relation": "recovered"}},
])
def test_historical_registration_rejects_foreign_or_related_fact_records(container, identity):
    from core.operations.diagnostics.adapters.registration import historical_observation

    facts = {
        "registration_diagnostics": {"failure_kind": "http_error", "operation": "profile_submit",
                                     "failure_stage": "profile", "http_status": 409,
                                     "auth_error": {"code": "account_deactivated"}},
        "route_failure": {"operation": "profile_submit", "transport_kind": "timeout",
                          "response_received": False, "replay_safe": False},
        "cause_diagnostics": {"http_status": 403, "auth_endpoint": "nextauth_signin",
                              "response_kind": "cloudflare_challenge"},
    }
    summary = {container: {**facts[container], **identity}} if container else {"cause_code": "account_deactivated", **identity}
    if container == "cause_diagnostics":
        summary["cause_code"] = "auth_cloudflare_challenge"
    run = {"id": 2, "task_id": 1, "execution_id": "current", "attempt_id": 3,
           "task_type": "registration", "status": "failed", "result_summary": summary}
    diagnostic = historical_observation(run)
    if container == "cause_diagnostics":
        assert diagnostic["primary"]["reason_code"] == "auth_cloudflare_challenge"
        assert diagnostic["primary"]["location"] is None
        assert "http_status" not in diagnostic["primary"]["evidence"]
    else:
        assert diagnostic is None or diagnostic["primary"] is None
    assert not (diagnostic or {}).get("actions")


@pytest.mark.parametrize("operation_summary", [{}, {"cause_code": "registration_failed"}])
def test_historical_registration_validates_source_summary_in_its_own_execution_domain(operation_summary):
    from core.operations.diagnostics.adapters.registration import historical_observation

    source = {"id": 88, "job_id": 9, "attempt_id": 3, "execution_id": "registration-current", "status": "failed"}
    run = {"id": 2, "task_id": 1, "source_system": "registration_jobs", "source_id": "9",
           "execution_id": "job-uuid", "attempt_id": 3, "registration_execution_id": "registration-current",
           "status": "failed", "task_type": "registration", "result_summary": operation_summary}
    for scope, expected in (({"run_id": 88, "execution_id": "registration-current"}, True),
                            ({"run_id": 2, "execution_id": "job-uuid"}, False),
                            ({"run_id": 88, "job_id": 10}, False)):
        result = historical_observation({**run, "registration_source": {
            **source, "result_summary": {"registration_diagnostics": {
                "scope": scope, "operation": "profile_submit", "failure_stage": "profile",
                "failure_kind": "http_error", "http_status": 409, "auth_error": {"code": "account_deactivated"},
            }},
        }})
        if expected:
            assert result["primary"]["reason_code"] == "protocol_auth_http_failed"
        else:
            assert result is None or result["primary"]["reason_code"] in {"registration_failed", "task_failure_diagnostics_missing"}


def test_recovery_attempt_is_historical_until_its_failed_operation_is_confirmed_recovered():
    from core.operations.diagnostics.adapters.registration import registration_observation

    diagnostic = registration_observation({
        "cause_code": "registration_profile_submission_unresolved", "route_recovery_blocked": True,
        "registration_diagnostics": {"failure_kind": "unknown", "failure_stage": "profile"},
        "registration_recovery_audit": [{"route_failure": {
            "operation": "profile_submit", "transport_kind": "timeout", "response_received": False, "replay_safe": False,
        }}],
    }, status="failed", driver="protocol_oss_2")
    assert diagnostic["related_causes"][0]["relation"] == "historical"


def test_historical_registration_filters_foreign_audit_and_postprocess_independently():
    from core.operations.diagnostics.adapters.registration import historical_observation

    result = historical_observation({
        "id": 2, "task_id": 1, "execution_id": "current", "status": "partial_success",
        "task_type": "registration", "result_summary": {
            "core_persisted": True, "cause_code": "internal.storage",
            "codex": {"status": "failed", "error_code": "account_deactivated", "scope": {"run_id": 999}},
            "twofa": {"status": "failed", "error_code": "mfa_invalid_code"},
            "registration_recovery_audit": [{"scope": {"execution_id": "foreign"},
                "route_failure": {"operation": "profile_submit", "transport_kind": "timeout"}}],
        },
    })
    assert result["primary"]["reason_code"] == "internal.storage"
    assert [issue["reason_code"] for issue in result["issues"]] == ["mfa_invalid_code"]
    assert not result["related_causes"]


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


def test_historical_registration_does_not_join_distinct_requests_at_the_same_operation():
    from core.operations.diagnostics.adapters.registration import historical_observation

    result = historical_observation({
        "id": 2, "task_id": 1, "execution_id": "current", "status": "failed", "task_type": "registration",
        "result_summary": {
            "registration_diagnostics": {"operation": "profile_submit", "failure_stage": "profile",
                                         "request_id": "current-profile", "failure_kind": "unknown"},
            "route_failure": {"operation": "profile_submit", "transport_kind": "timeout",
                              "response_received": False, "replay_safe": False, "request_id": "older-profile"},
        },
    })
    assert not result["actions"]
    assert "transport_kind" not in result["primary"]["evidence"]


@pytest.mark.parametrize("source_identity,expect_action", [
    ({"request_id": "current-profile", "route_attempt_no": 2}, True),
    ({"request_id": "other-profile", "route_attempt_no": 2}, False),
    ({"request_id": "current-profile", "route_attempt_no": 3}, False),
    ({"request_id": "current-profile", "operation": "password_create"}, False),
    ({"route_attempt_no": 2}, False),
])
@pytest.mark.parametrize("identity_in_scope", [False, True])
def test_operation_and_registration_sources_merge_request_facts_only_when_request_matches(
    source_identity, expect_action, identity_in_scope,
):
    from core.operations.diagnostics.adapters.registration import historical_observation

    operation = {
        "id": 2, "task_id": 1, "source_system": "registration_jobs", "source_id": "9",
        "execution_id": "operation-execution", "registration_execution_id": "registration-execution",
        "attempt_id": 3, "status": "failed", "task_type": "registration",
        "result_summary": {"registration_diagnostics": {
            "request_id": "current-profile", "operation": "profile_submit", "failure_stage": "profile",
            "failure_kind": "unknown", "route_attempt_no": 2,
            "scope": {"run_id": 2, "execution_id": "operation-execution"},
        }},
        "registration_source": {
            "id": 88, "job_id": 9, "attempt_id": 3, "execution_id": "registration-execution", "status": "failed",
            "result_summary": {"cause_code": "protocol_auth_transport_failed", "route_failure": {
                "operation": "profile_submit", "transport_kind": "timeout", **source_identity,
                "response_received": False, "replay_safe": False,
                "scope": {"run_id": 88, "execution_id": "registration-execution"},
            }},
        },
    }
    if identity_in_scope:
        for facts in (operation["result_summary"]["registration_diagnostics"],
                      operation["registration_source"]["result_summary"]["route_failure"]):
            for key in ("request_id", "route_attempt_no"):
                if key in facts:
                    facts["scope"][key] = facts.pop(key)
    before = deepcopy(operation)
    result = historical_observation(operation)
    assert bool(result["actions"]) is expect_action
    assert (result["primary"]["evidence"].get("transport_kind") == "timeout") is expect_action
    assert result["primary"]["reason_code"] == (
        "protocol_auth_transport_failed" if expect_action else "protocol_failure_evidence_missing"
    )
    assert result["primary"]["location"]["operation"] == "profile_submit"
    assert result["primary"]["location"]["request_id"] is None
    assert operation == before


def test_operation_and_registration_sources_keep_distinct_valid_request_facts_separate():
    from core.operations.diagnostics.adapters.registration import historical_observation

    operation = {
        "id": 2, "task_id": 1, "source_system": "registration_jobs", "source_id": "9",
        "execution_id": "operation-execution", "registration_execution_id": "registration-execution",
        "attempt_id": 3, "status": "failed", "task_type": "registration",
        "result_summary": {"registration_diagnostics": {
            "request_id": "current-profile", "operation": "profile_submit", "failure_stage": "profile",
            "failure_kind": "unknown",
        }},
        "registration_source": {
            "id": 88, "job_id": 9, "attempt_id": 3, "execution_id": "registration-execution", "status": "failed",
            "result_summary": {"registration_diagnostics": {
                "request_id": "other-profile", "operation": "profile_submit", "failure_stage": "profile",
                "failure_kind": "transport_error", "exception_type": "TimeoutError",
            }},
        },
    }
    result = historical_observation(operation)
    assert result["primary"]["reason_code"] == "protocol_failure_evidence_missing"
    assert not result["actions"]


@pytest.mark.parametrize("code_key", ["cause_code", "error_code"])
@pytest.mark.parametrize("reason_in_current", [False, True])
def test_operation_and_registration_sources_do_not_attach_unowned_reason_to_request(code_key, reason_in_current):
    from core.operations.diagnostics.adapters.registration import historical_observation

    request = {"registration_diagnostics": {
        "request_id": "current-profile", "operation": "profile_submit", "failure_stage": "profile",
        "failure_kind": "unknown",
    }}
    reason = {code_key: "account_deactivated"}
    result = historical_observation({
        "id": 2, "task_id": 1, "source_system": "registration_jobs", "source_id": "9",
        "execution_id": "operation-execution", "registration_execution_id": "registration-execution",
        "attempt_id": 3, "status": "failed", "task_type": "registration",
        "result_summary": reason if reason_in_current else request,
        "registration_source": {
            "id": 88, "job_id": 9, "attempt_id": 3, "execution_id": "registration-execution", "status": "failed",
            "result_summary": request if reason_in_current else reason,
        },
    })
    assert result["primary"]["reason_code"] == (
        "account.deactivated" if reason_in_current else "protocol_failure_evidence_missing"
    )
    assert (result["primary"]["location"] is None) is reason_in_current
    assert not result["actions"]


def test_historical_registration_does_not_accept_foreign_nested_auth_code_from_audit():
    from core.operations.diagnostics.adapters.registration import historical_observation

    result = historical_observation({
        "id": 2, "task_id": 1, "execution_id": "current", "status": "failed", "task_type": "registration",
        "result_summary": {"cause_code": "internal.storage", "registration_recovery_audit": [{
            "registration_diagnostics": {"operation": "profile_submit", "failure_stage": "profile",
                                         "failure_kind": "http_error", "http_status": 409,
                                         "auth_error": {"code": "invalid_state", "scope": {"run_id": 999}}},
        }]},
    })
    assert all(item["reason_code"] != "account_create_invalid_state" for item in result["related_causes"])


@pytest.mark.parametrize("identity", [{"scope": {"run_id": 999}}, {"relation": "historical"}])
def test_registration_historical_rejection_survives_common_legacy_normalization(identity):
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic
    from core.operations.diagnostics.normalize import normalize_diagnostic

    run = {"id": 2, "run_id": 2, "task_id": 1, "execution_id": "current", "status": "failed",
           "task_type": "registration", "result_summary": {"cause_code": "account_deactivated", **identity}}
    normalized = normalize_diagnostic(context=run, observation=adapt_historical_diagnostic(run), evidence=[], legacy=run)
    assert normalized["primary"]["resolution"] == "missing"
    assert normalized["primary"]["reason_code"] != "account_deactivated"
