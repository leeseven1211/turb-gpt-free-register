"""旧终态诊断的纯函数和游标替身契约。"""
from tests.storage_support import internal_diagnostic_probes as probes
from collections import Counter
from contextlib import nullcontext
from copy import deepcopy
import json
from unittest.mock import patch
import pytest
from core.integrations.c2a.monitor import _settle_target
from core.operations import progress, task_gateway
from core.registration.service import _build_retry_info
from core.storage.operations import bulk_retry_reconcile, runtime
from tests.storage_support.operations_legacy_terminal_double import _TerminalRead, _FinishCursor, _event








def test_finish_run_uses_saved_context_without_page_projection():
    def finish(diagnostic):
        cursor = _FinishCursor()
        parent_states = []

        def reconcile(cur, parent_id, *, child_task_id):
            parent_states.append(bulk_retry_reconcile._ordinary_state([cur.run]))

        with (
            patch.object(progress, "build_progress_snapshot", side_effect=AssertionError("终态调用页面步骤图")),
            patch.object(runtime, "build_progress_snapshot", side_effect=AssertionError("终态调用页面步骤图"), create=True),
            patch.object(runtime, "_reconcile_parent_task_cur", side_effect=reconcile),
            patch("core.storage.operations.diagnostics.write_terminal_diagnostic_cur",
                  side_effect=lambda cur, *, run, observation, legacy: {**run, "diagnostic": observation}),
        ):
            result = runtime.finish_run(2, status="failed", error="密码页显示明确错误", _settlement_conn=cursor,
                                        result_summary={"cause_code": "password_change_required"}, diagnostic=diagnostic)
        return result, cursor.actions, parent_states[0]

    baseline, actions, parent = finish(None)
    diagnosed, actions_with_diagnostic, parent_with_diagnostic = finish({"reason_code": "fixture.other_reason"})
    assert actions_with_diagnostic == actions == [{"action": "retry", "label": "重新执行"}]
    assert diagnosed["status"] == baseline["status"] == "failed"
    assert diagnosed["result_summary"] == baseline["result_summary"]
    assert diagnosed["result_summary"]["outcome"] == "request_unknown"
    assert diagnosed["result_summary"]["cause_code"] == "password_change_required"
    assert diagnosed["error_code"] == baseline["error_code"] == "password_change_required"
    assert diagnosed["data"]["remote_receipt"] == baseline["data"]["remote_receipt"]
    assert parent_with_diagnostic == parent
    assert parent["status"] == "attention_required"
    assert parent["actions"][0]["action"] == "reconcile"


def test_ordinary_retry_calls_are_unchanged_after_diagnostic():
    controls = {"id": 3, "status": "attention_required", "result_summary": {"outcome": "request_unknown"}}

    def retry(task):
        business_calls = []
        with (
            patch("core.bulk_operations.execution.retry_managed", return_value=None),
            patch.object(task_gateway._operation(), "retry_runtime_task",
                         side_effect=lambda task_id, **kwargs: business_calls.append((task_id, kwargs)) or {"id": 7}),
            patch.object(task_gateway, "notify_dispatch", side_effect=lambda: business_calls.append("dispatch")),
        ):
            return task_gateway.default_operation_retry(task), business_calls

    retry_info, business_calls = retry(controls)
    assert retry({**controls, "diagnostic": {"reason_code": "fixture.remote_pending"}}) == (retry_info, business_calls)
    assert retry_info["accepted"] is True
    assert business_calls == [(3, {"trigger": "manual_retry", "data": {"retry_action": "manual_retry"}}), "dispatch"]


@pytest.mark.parametrize(("task_type", "status", "error", "summary", "stage", "events", "expected"), [
    ("email_change", "attention_required", "邮箱换绑结果待核验",
     {"outcome": "request_unknown", "reconcile_required": True, "cause_code": "email_change_submit_unconfirmed"},
     "email_change", [], ("workflow", "email_change_receipt_missing", "email_change", None, "inferred")),
    ("token_refresh", "failed", "密码页显示明确错误",
     {"outcome": "request_unknown", "cause_code": "password_change_required"},
     "login_password", [_event("login_password", "failed")],
     ("external", "password_change_required", "login_password", "1", "explicit")),
    ("registration_resume", "failed",
     "registration_failed: RuntimeError: 无法切换到创建密码页：create_account_password_navigation_timeout",
     {"cause_code": "registration_failed"}, "password", [_event("password", "failed")],
     ("workflow", "password_entry_navigation_timeout", "password", "1", "explicit")),
    ("codex_retry", "failed", "temporary failure", {"outcome": "failed"}, "queued", [],
     ("internal", "codex_retry_failure_diagnostics_missing", None, None, None)),
    ("codex_retry", "failed", "temporary failure", {}, "network", [_event("network", "success")],
     ("internal", "network_failure_diagnostics_missing", "network", "1", "inferred")),
    ("codex_retry", "failed", "未找到 Node 可执行文件，请确认已安装 Node.js 并加入 PATH，当前路径不可用",
     {}, "network", [_event("network", "success")], ("configuration", "configuration.missing", "login", None, "inferred")),
    ("plan_check", "failed", "自动刷新 AT 失败：未收到登录验证码邮件",
     {"auto_refresh_at": {"attempted": True, "ok": False, "status": "failed",
                          "cause_code": "email_otp_no_mail", "error": "未收到登录验证码邮件"}},
     "plan_check", [_event("plan_check", "failed", 2)], ("external", "email_otp_no_mail", "login_password", "2", "explicit")),
    ("token_refresh", "success", "", {}, "token", [_event("authenticate", "failed"), _event("token", "success", 2)],
     (None, None, "authenticate", "1", "explicit")),
    ("codex_retry", "failed", "temporary failure", {}, "network",
     [_event("network", "failed"), _event("network", "running", 2)],
     ("internal", "network_failure_diagnostics_missing", "network", "1", "explicit")),
    ("codex_retry", "failed", "temporary failure", {}, "network",
     [_event("network", "failed"), _event("network", "success", 2)],
     ("internal", "network_failure_diagnostics_missing", "network", "2", "inferred")),
    ("codex_retry", "failed", "temporary failure", {}, "complete",
     [_event("network", "success"), _event("complete", "running", 2)],
     ("internal", "network_failure_diagnostics_missing", "network", "1", "inferred")),
    ("codex_retry", "failed", "temporary failure", {}, "network",
     [_event("login_password", "failed"), _event("login_password", "skipped", 2), _event("network", "success", 3)],
     ("internal", "login_password_failure_diagnostics_missing", "login_password", "1", "explicit")),
    ("account_completion", "failed", "temporary failure",
     {"child_tasks": [{"task_id": 9, "status": "failed", "task_type": "token_refresh",
                       "failure_stage": "login_password", "failure_event_id": "77"}]}, "complete", [],
     ("internal", "login_password_failure_diagnostics_missing", "login_password", "77", "inferred")),
])
def test_legacy_terminal_codes_match_pre_change_samples(task_type, status, error, summary, stage, events, expected):
    from core.storage.operations.terminal_errors import legacy_terminal_error_fields, read_legacy_stage_context

    run = {"id": 2, "progress_stage": stage,
           "progress_steps": {event["stage"]: event["detail"]["step_state"] for event in events}}
    stage_context = probes.legacy_stage(_TerminalRead(events), run, summary)
    (category, code, raw), patch_fields = legacy_terminal_error_fields(error, task_type, status, summary, stage_context)
    assert (category, code, patch_fields.get("failure_stage"), patch_fields.get("failure_event_id"),
            patch_fields.get("failure_evidence")) == expected
    assert raw == (error or None)


@pytest.mark.parametrize("error", ["remail_order_request_unknown", "registration_identity_verification_required", "invalid_auth_step"])
def test_registration_retry_still_uses_fixed_error_text(error):
    from core.storage.operations.terminal_errors import legacy_terminal_error_fields

    summary = {"cause_code": "registration_failed"}
    controls = {"id": 2, "status": "failed", "error_message": error}
    (_, _, stored_error), _ = legacy_terminal_error_fields(error, "registration_resume", "failed", summary, {})
    baseline = _build_retry_info(controls, account=None, successful_retry=None)
    with_diagnostic = _build_retry_info({**controls, "error_message": stored_error,
                                        "diagnostic": {"reason_code": "registration.local.failure"}},
                                       account=None, successful_retry=None)
    assert not baseline["retryable"]
    assert with_diagnostic == baseline


def test_c2a_monitor_still_consumes_legacy_run_code_fallback():
    from core.storage.operations.terminal_errors import legacy_terminal_error_fields

    (_, code, _), _ = legacy_terminal_error_fields("C2A 回传异常", "c2a_session_reimport", "failed", {}, {})
    run = {"id": 2, "account_id": 3, "email_snapshot": "test@example.test", "status": "failed",
           "backend": "fixture", "remote_id": "remote", "monitor_managed": True, "result_summary": {}}

    def settle(fields):
        row = {"account_id": 3, "email": "test@example.test"}
        target = {"task_id": 4, "state": "pending", "key": "原回传任务"}
        counts = {"reasons": Counter()}
        active = _settle_target("fixture", row, "remote", target, {4: {**run, **fields}}, counts, 100)
        return row, target, counts, active

    baseline = settle({"error_code": "task_failure_diagnostics_missing"})
    with_diagnostic = settle({"error_code": code,
                              "diagnostic": {"reason_code": "c2a_remote_account_missing"}})
    assert with_diagnostic == baseline
    assert with_diagnostic[1]["state"] == "pending"
    assert settle({"error_code": "c2a_remote_account_missing"})[1]["state"] == "done"


def _mixed_children(child_id):
    return {
        "child_tasks": [child_id, {"task_id": 11, "status": "failed",
                                  "failure_stage": "network", "failure_event_id": "22"}],
        "child_result": {"task_id": 10, "status": "failed",
                         "failure_stage": "login_password", "failure_event_id": "21"},
    }


@pytest.mark.parametrize("child_id", [10, "10"])
def test_scalar_child_reference_keeps_public_reason_order(child_id):
    from core.bulk_operations.results import project_one
    from core.storage.operations.bulk_common import public_target_result
    from core.storage.operations.terminal_errors import legacy_terminal_error_fields

    summary = _mixed_children(child_id)
    original = deepcopy(summary)
    (_, code, error), context = legacy_terminal_error_fields("temporary failure", "account_completion", "failed", summary, {})
    run = {"status": "failed", "result_summary": {**summary, **context}, "error_code": code, "error_message": error}
    projection = project_one({"run": run}, operation_key="account_completion")
    result = public_target_result(projection, summary=run["result_summary"], message=error, error_code=code)
    assert result["reason"]["code"] == "login_password_failure_diagnostics_missing"
    assert run["result_summary"]["failure_event_id"] == "21"
    assert summary == original
