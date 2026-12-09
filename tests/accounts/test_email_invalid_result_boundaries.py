"""邮箱失效事实从账号执行结果进入标记与终态诊断的边界。"""
from contextlib import nullcontext
from copy import deepcopy
from unittest.mock import Mock, patch

import pytest

from core import db
from core.auth.browser.auth_context import CancellationRequested
from core.accounts import operation_settings, setup_execution
from core.codex import retry_service
from core.operations import task_gateway
from core.operations.runtime import OperationAccountDeactivated
from core.runtime import capabilities


def _marked_receipt(account_ids):
    return {
        "updated_count": len(account_ids), "pool_updated_count": 0,
        "allocation_updated_count": 0, "matched_account_count": len(account_ids),
        "matched_pool_count": 0, "matched_allocation_count": 0,
        "account_ids": list(account_ids), "skipped": [],
    }


def _invalid_reset_result(*, unknown=False):
    return {
        "ok": False, "status": "failed", "error": "email_resource_invalid",
        "cause_code": "email_resource_invalid", "message": "邮箱失效：邮箱不存在或已撤销",
        "password_driver": "protocol", "stage": "wait_otp", "failure_stage": "wait_otp",
        "mutation_submitted": False, "action_dispatched": False,
        "remote_receipt_state": "unknown" if unknown else "not_submitted",
        **({"request_unknown": True, "outcome": "request_unknown"} if unknown else {}),
        "diagnostic": {"primary": {
            "reason_code": "email_resource_invalid", "resolution": "identified",
            "component": "generic_api", "location": {"stage": "wait_otp"},
        }},
    }


def _setup_context(events):
    from tests.accounts.test_completion_execution_boundaries import execution_context

    context = execution_context(data={"steps": ["password"]}, events=events)
    context.task_type = "password_reset_required"
    context.storage_scope = lambda: nullcontext()
    context.checkpoint = Mock()
    context.is_cancel_requested = Mock(return_value=False)
    context.remote_request_receipt.side_effect = lambda **_: events.append("receipt")
    return context


def _run_setup(context, result):
    with (
        patch.object(operation_settings, "completion_settings_from_snapshot", return_value={
            "password_driver": "protocol", "twofa_driver": "protocol", "plan_check_driver": "protocol",
        }),
        patch.object(capabilities, "account_setup_unavailable", return_value=None),
        patch.object(retry_service, "run_twofa_worker", return_value=deepcopy(result)),
    ):
        return setup_execution.handle_native_account_setup(context)


@pytest.mark.parametrize("unknown,want_status", [(False, "failed"), (True, "request_unknown")])
def test_password_reset_marks_invalid_mailbox_without_rewriting_original_receipt(unknown, want_status):
    """标记缺失或按终态跳过未知结果时，应在账号收口处暴露。"""
    events, marked = [], []
    context = _setup_context(events)

    def mark(account_ids, **kwargs):
        assert kwargs["invalid"] is True
        assert kwargs["expected_emails"] == {41: "boundary@example.test"}
        assert kwargs.get("icloud_account_id") is None
        assert kwargs["execution_fence"] == context.execution_fence
        events.append("mark")
        marked.extend(account_ids)
        return _marked_receipt(account_ids)

    with patch.object(db, "set_accounts_email_invalid", side_effect=mark):
        result = _run_setup(context, _invalid_reset_result(unknown=unknown))

    assert marked == [41]
    assert events == ["receipt", "mark", "finish"]
    assert result.status == want_status
    assert result.error == "email_resource_invalid"
    assert result.diagnostic["primary"]["reason_code"] == "email_resource_invalid"
    assert result.summary["email_invalid_marking"]["status"] == "marked"
    if unknown:
        assert result.summary["remote_receipt_state"] == "unknown"
        assert result.summary["outcome"] == "request_unknown"


def test_password_reset_marking_storage_failure_is_additional_issue():
    events = []
    context = _setup_context(events)
    with patch.object(db, "set_accounts_email_invalid", side_effect=RuntimeError("本地存储故障")):
        result = _run_setup(context, _invalid_reset_result())

    assert result.status == "failed"
    assert result.error == "email_resource_invalid"
    assert result.diagnostic["primary"]["reason_code"] == "email_resource_invalid"
    assert any(item["reason_code"] == "internal.storage" for item in result.diagnostic["issues"])
    assert result.summary["email_invalid_marking"]["status"] == "failed"
    assert result.summary["email_invalid_marking"]["cause_code"] == "internal.storage"


@pytest.mark.parametrize("error_type", [
    task_gateway.OperationLeaseLost, task_gateway.OperationSettlementPending,
    task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced,
])
def test_password_reset_marking_control_failure_cannot_finish_old_execution(error_type):
    context = _setup_context([])
    error = error_type("原执行已失效")
    with patch.object(db, "set_accounts_email_invalid", side_effect=error), pytest.raises(error_type) as raised:
        _run_setup(context, _invalid_reset_result())

    assert raised.value is error
    context.finish.assert_not_called()


def test_password_reset_cancelled_checkpoint_does_not_mark_or_finish():
    context = _setup_context([])
    context.checkpoint.side_effect = task_gateway.OperationCancelled("任务已取消")
    marked = []
    with (
        patch.object(db, "set_accounts_email_invalid", side_effect=lambda ids, **_: marked.extend(ids)),
        pytest.raises(task_gateway.OperationCancelled),
    ):
        _run_setup(context, _invalid_reset_result())

    assert marked == []
    context.finish.assert_not_called()


def _at_context():
    from tests.accounts.test_at_network_recovery import _Context

    context = _Context()
    context.account_id = 7
    context.email = "at-network@example.test"
    context.storage_scope = lambda: nullcontext()
    context.execution_fence = {"run_id": 27, "execution_id": "fixture-at-execution", "lease_token": "fixture-at-lease"}
    context.checkpoint = Mock()
    context.is_cancel_requested = Mock(return_value=False)
    return context


def _run_at(result, context, *, writeback=True):
    from tests.accounts.test_at_network_recovery import AtNetworkRecoveryTests

    # 复用真实 worker 的网络与资源 fixture，仅替换外部认证和持久存储。
    fixture = AtNetworkRecoveryTests(methodName="runTest")
    return fixture.run_worker([result], context=context, roxy_fallback=True, writeback=writeback)


def _invalid_at_result():
    return {
        "ok": False, "status": "failed", "error": "email_otp_failed",
        "roxy_fallback_allowed": False, "remote_request_started": True,
        "auth_diagnostics": {
            "operation": "email_otp", "failure_kind": "mailbox_error",
            "mailbox_error_code": "email_resource_invalid", "exception_type": "GenericApiMailError",
        },
    }


def test_at_invalid_mailbox_marks_after_business_writeback_and_stops_without_fallback():
    context, marked = _at_context(), []

    def mark(account_ids, **kwargs):
        assert kwargs["expected_emails"] == {7: "at-network@example.test"}
        assert kwargs["execution_fence"] == context.execution_fence
        assert kwargs.get("icloud_account_id") is None
        marked.extend(account_ids)
        return _marked_receipt(account_ids)

    with patch.object(db, "set_accounts_email_invalid", side_effect=mark):
        result, calls, _, _, reporter = _run_at(_invalid_at_result(), context)

    assert marked == [7]
    assert len(calls) == 1
    assert result["error"] == "email_otp_failed"
    assert result["auth_diagnostics"]["mailbox_error_code"] == "email_resource_invalid"
    assert context.state == "unknown"
    assert result["email_invalid_marking"]["status"] == "marked"
    terminal = reporter.finish.call_args.kwargs
    assert terminal["status"] != "success"
    assert terminal["result_summary"]["email_invalid_marking"]["status"] == "marked"
    assert terminal["diagnostic"]["primary"]["reason_code"] == "email_resource_invalid"


def test_at_marking_failure_is_visible_without_replacing_mailbox_failure():
    with patch.object(db, "set_accounts_email_invalid", side_effect=RuntimeError("本地存储故障")):
        result, calls, _, _, reporter = _run_at(_invalid_at_result(), _at_context())

    assert len(calls) == 1
    assert result["error"] == "email_otp_failed"
    terminal = reporter.finish.call_args.kwargs
    assert terminal["diagnostic"]["primary"]["reason_code"] == "email_resource_invalid"
    assert any(item["reason_code"] == "internal.storage" for item in terminal["diagnostic"]["issues"])
    assert terminal["result_summary"]["email_invalid_marking"]["status"] == "failed"


def test_at_unconfirmed_business_writeback_does_not_mark_email():
    marked = []
    with patch.object(db, "set_accounts_email_invalid", side_effect=lambda ids, **_: marked.extend(ids)):
        result, calls, _, _, reporter = _run_at(_invalid_at_result(), _at_context(), writeback=False)

    assert marked == []
    assert len(calls) == 1
    assert result["error"] == "email_otp_failed"
    assert "email_invalid_marking" not in result
    assert reporter.finish.call_args.kwargs["diagnostic"]["primary"]["reason_code"] == "email_resource_invalid"


@pytest.mark.parametrize("error_type", [
    task_gateway.OperationLeaseLost, task_gateway.OperationSettlementPending,
])
def test_at_marking_control_failure_is_propagated(error_type):
    error = error_type("原执行已失效")
    with patch.object(db, "set_accounts_email_invalid", side_effect=error), pytest.raises(error_type) as raised:
        _run_at(_invalid_at_result(), _at_context())
    assert raised.value is error


def test_at_marking_deactivation_reaches_original_gateway_control_path():
    error = OperationAccountDeactivated("账号已停用")
    with patch.object(db, "set_accounts_email_invalid", side_effect=error), pytest.raises(OperationAccountDeactivated) as raised:
        _run_at(_invalid_at_result(), _at_context())
    assert raised.value is error


def test_at_marking_auth_cancellation_uses_existing_cancel_receipt():
    with patch.object(db, "set_accounts_email_invalid", side_effect=CancellationRequested("用户取消")):
        result, calls, _, _, reporter = _run_at(_invalid_at_result(), _at_context())
    assert len(calls) == 1
    assert result["error_code"] == "refresh_cancelled"
    assert result["reconcile_required"] is True
    assert reporter.finish.call_args.kwargs["result_summary"]["cause_code"] == "refresh_cancelled"
