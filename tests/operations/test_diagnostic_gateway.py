"""验证诊断结算与观察不会改变旧业务契约。"""
import json
from types import MappingProxyType, SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from core.operations import run_log, runtime, task_gateway as gateway
from core.operations.progress import build_progress_snapshot
from core.operations.settlement_contracts import seal_intent, thaw
from core.storage import postgres


@pytest.fixture(autouse=True)
def offline_storage_guard():
    with patch.object(postgres, "connect", side_effect=AssertionError("纯测试不得连接数据库")), \
         patch.object(postgres, "database_url", side_effect=AssertionError("纯测试不得读取数据库配置")):
        yield


def observation():
    return {
        "actions": [{"operation": "mfa_activate", "submission": "not_submitted"}],
        "primary": {
            "kind": "error",
            "reason_code": "twofa_prior_activation_unconfirmed",
            "evidence": {"refs": [{"kind": "event", "event_id": "14"}]},
        },
    }


class LocalFinishStore:
    def __init__(self, *, row=None, failure=None):
        self.calls = []
        self.row = row
        self.failure = failure

    def finish_run(self, run_id, **values):
        self.calls.append(values)
        if self.failure is not None:
            raise self.failure
        return self.row if self.row is not None else {
            "id": run_id,
            "status": values["status"],
            "result_summary": values["result_summary"],
            **({"diagnostic": values["diagnostic"], "diagnostic_revision": 1}
               if "diagnostic" in values else {}),
        }

    def is_run_cancel_requested(self, _run_id, _token):
        return False


def context():
    return gateway.OperationHandlerContext({"id": 7, "task_id": 8}, execution_id="fixture-execution")


def test_four_position_arguments_and_legacy_serialized_keys_are_unchanged():
    result = gateway.OperationResult("failed", {"cause_code": "old_code"}, "原消息", "原错误")
    assert result.as_dict() == {
        "status": "failed", "ok": False, "message": "原消息", "error": "原错误",
        "result_summary": {"cause_code": "old_code"},
    }
    with pytest.raises(TypeError):
        gateway.OperationResult("failed", {}, "", None, observation())
    with pytest.raises(TypeError):
        gateway.OperationResult("failed", {}, "", None, diagnostic_revision=99)


@pytest.mark.parametrize("build", [
    lambda ctx, diagnostic: ctx.finish(gateway.OperationResult("failed", {"cause_code": "old_code"},
                                                               "原错误", "原错误", diagnostic=diagnostic)),
    lambda ctx, diagnostic: ctx.finish({"status": "failed", "cause_code": "old_code",
                                        "message": "原错误", "error": "原错误", "diagnostic": diagnostic,
                                        "diagnostic_revision": 99}),
    lambda ctx, diagnostic: ctx.finish(status="failed", result_summary={"cause_code": "old_code"},
                                        message="原错误", error="原错误", diagnostic=diagnostic),
])
def test_finish_accepts_all_result_shapes_without_scanning_diagnostic_as_summary(build):
    store = LocalFinishStore()
    wanted = observation()
    with patch.object(gateway, "_operation", return_value=store):
        ctx = context()
        returned = build(ctx, wanted)
    assert store.calls == [{
        "status": "failed", "message": "原错误", "error": "原错误",
        "result_summary": {"cause_code": "old_code", "execution_id": "fixture-execution", "lease_owner": "released"},
        "diagnostic": wanted, "execution_id": "fixture-execution", "lease_token": None,
    }]
    assert returned["diagnostic"] == ctx.last_result.as_dict()["diagnostic"] == wanted
    assert ctx.last_result.as_dict()["diagnostic_revision"] == 1


def test_constructor_and_mapping_unknown_keep_diagnostic_and_original_reconcile_policy():
    wanted = observation()
    direct = gateway.OperationResult.request_unknown("原消息", {"remote_receipt": "legacy"}, diagnostic=wanted)
    mapped = gateway._coerce_operation_result({
        "status": "unknown", "message": "原消息", "remote_receipt": "legacy", "diagnostic": wanted,
    })
    assert mapped.as_dict() == direct.as_dict() == {
        "status": "request_unknown", "ok": False, "message": "原消息", "error": "原消息",
        "result_summary": {"outcome": "request_unknown", "reconcile_required": True, "remote_receipt": "legacy"},
        "diagnostic": wanted,
    }


def test_forwarding_operation_result_diagnostic_preserves_actions_and_refs():
    wanted = observation()
    original = gateway.OperationResult.success(diagnostic=wanted)
    forwarded = gateway._coerce_operation_result({"status": "success", "diagnostic": original.diagnostic})
    assert forwarded.as_dict()["diagnostic"] == wanted


def test_resealing_existing_intent_payload_preserves_digest_and_observation():
    original = seal_intent(kind="terminal", origin={}, transition_id="fixture", payload={
        "status": "failed", "diagnostic": observation(), "result_summary": {"cause_code": "legacy"},
    })
    checked = seal_intent(kind=original.kind, origin=original.origin, transition_id=original.transition_id,
                         payload=original.payload)
    assert checked.request_digest == original.request_digest
    assert thaw(checked.payload) == thaw(original.payload)


@pytest.mark.parametrize("untrusted", [
    {"actions": ({"operation": "mfa_activate"},)},
    MappingProxyType({"aggregate": MappingProxyType({"reason_groups": (
        MappingProxyType({"reason_code": "twofa_prior_activation_unconfirmed", "count": 1}),
    ) * 21})}),
])
def test_only_system_frozen_tuple_shape_is_accepted_and_still_uses_contract_limits(untrusted):
    result = gateway.OperationResult.success(diagnostic=untrusted).as_dict()
    assert result["diagnostic"]["primary"]["reason_code"] == "task_failure_diagnostics_missing"


def test_confirmed_actual_result_is_independent_of_input_and_returned_copies():
    saved = {
        "status": "attention_required",
        "result_summary": {"outcome": "request_unknown", "receipt": {"source": "actual"}},
        "diagnostic": observation(),
        "diagnostic_revision": 3,
        "error_message": "原回执",
    }
    store = LocalFinishStore(row=saved)
    with patch.object(gateway, "_operation", return_value=store):
        ctx = context()
        requested = gateway.OperationResult.success({"receipt": {"source": "requested"}},
                                                    diagnostic={"primary": None})
        returned = ctx.finish(requested)
        saved["diagnostic"]["primary"]["evidence"]["refs"][0]["event_id"] = "20"
        returned["diagnostic"]["primary"]["evidence"]["refs"][0]["event_id"] = "21"
        returned["result_summary"]["receipt"]["source"] = "caller"
        replay = ctx.finish(requested)
    assert replay["diagnostic"]["primary"]["evidence"]["refs"][0]["event_id"] == "14"
    assert ctx.last_result.status == "request_unknown"
    assert ctx.last_result.summary["receipt"] == {"source": "actual"}
    assert ctx.last_result.as_dict()["diagnostic_revision"] == 3
    with pytest.raises(TypeError):
        ctx.last_result.diagnostic["primary"]["evidence"]["refs"][0]["event_id"] = "22"
    assert len(store.calls) == 1


def test_defer_with_terminal_acknowledgement_keeps_snapshot_and_revision():
    saved = {
        "status": "attention_required",
        "result_summary": {"outcome": "request_unknown", "receipt": "already-written"},
        "diagnostic": observation(),
        "diagnostic_revision": 1,
    }
    with patch.object(gateway.OperationHandlerContext, "_submit_transition", return_value={"actual_result": saved}), \
         patch.object(gateway.OperationHandlerContext, "checkpoint"):
        ctx = context()
        result = ctx.defer(delay_seconds=4, reason="老回执",
                           data={"resume": True}, stage="remote_sync")
    assert result["status"] == "failed"
    assert result["database_status"] == "attention_required"
    assert result["result_summary"]["receipt"] == "already-written"
    assert result["diagnostic"] == observation()
    assert result["diagnostic_revision"] == 1


def cyclic_observation():
    data = {}
    data["primary"] = data
    return data


@pytest.mark.parametrize("payload, reason", [
    (observation(), "twofa_prior_activation_unconfirmed"),
    (cyclic_observation(), "task_failure_diagnostics_missing"),
    ({"primary": {"evidence": {"http_status": object()}}}, "task_failure_diagnostics_missing"),
])
def test_native_exception_diagnostic_preserves_original_failure_and_validates_payload(payload, reason):
    from core.operations import concurrency

    store = LocalFinishStore()
    execution = SimpleNamespace(execution_id="fixture-execution", claimed_run={"id": 7, "task_id": 8})

    def handler(_context):
        error = RuntimeError("原任务错误")
        error.operation_diagnostic = payload
        raise error

    with patch.object(gateway, "_operation", return_value=store), \
         patch.object(gateway, "_OPERATION_HANDLERS", {"synthetic": handler}), \
         patch.object(concurrency, "current_execution", return_value=execution), \
         patch.object(concurrency, "validate_execution", return_value=True), \
         patch.object(concurrency, "set_execution_state", return_value=True):
        result = gateway._execute_operation_handler("synthetic", 7)
    assert len(store.calls) == 1
    assert result["status"] == store.calls[0]["status"] == "failed"
    assert result["error"] == store.calls[0]["error"] == "RuntimeError: 原任务错误"
    assert store.calls[0]["diagnostic"]["primary"]["reason_code"] == reason


@pytest.mark.parametrize("bad_diagnostic", [
    {"primary": {"evidence": {"http_status": float("nan")}}},
    {"primary": {"evidence": {"http_status": object()}}},
    cyclic_observation(),
    {"primary": {"evidence": {"refs": [{"kind": "event", "summary": "诊" * 200}] * 110}}},
])
def test_invalid_observation_is_fixed_gap_before_intent_freeze(bad_diagnostic):
    summary = {"receipt": {"accepted": True}, "cause_code": "legacy", "next_actions": ["inspect"]}
    request = {"status": "failed", "error": "原错误", "result_summary": summary, "diagnostic": bad_diagnostic}
    first = seal_intent(kind="terminal", origin={}, payload=request, transition_id="fixture")
    second = seal_intent(kind="terminal", origin={}, payload=dict(reversed(list(request.items()))),
                         transition_id="fixture")
    assert first.request_digest == second.request_digest
    assert thaw(first.payload)["diagnostic"]["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert thaw(first.payload)["result_summary"] == summary
    assert thaw(first.payload)["status"] == "failed"
    assert thaw(first.payload)["error"] == "原错误"


def test_mapping_with_cyclic_observation_does_not_block_a_business_result():
    store = LocalFinishStore()
    with patch.object(gateway, "_operation", return_value=store):
        ctx = context()
        returned = ctx.finish({"status": "success", "receipt": {"accepted": True},
                               "diagnostic": cyclic_observation()})
    assert returned["result_summary"]["receipt"] == {"accepted": True}
    assert returned["diagnostic"]["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert returned["status"] == "success"


def test_business_storage_failure_uses_existing_frozen_result_recovery():
    store = LocalFinishStore(failure=OSError("模拟原终态存储失败"))
    with patch.object(gateway, "_operation", return_value=store):
        ctx = context()
        with pytest.raises(gateway.OperationSettlementPending):
            ctx.finish(gateway.OperationResult.failed("原错误", diagnostic=observation()))
        frozen = ctx._settlement_intent
        store.failure = None
        replay = ctx.finish(gateway.OperationResult.failed("原错误", diagnostic=observation()))
    assert ctx._settlement_intent is frozen
    assert store.calls[0] == store.calls[1]
    assert replay["diagnostic"] == observation()


def test_diagnostic_observation_cannot_influence_the_legacy_progress_snapshot():
    stage_event = {"id": 11, "run_id": 7, "event_type": "stage.running", "stage": "password",
                   "created_at": "2026-12-02T00:00:00+00:00", "message": "原阶段"}
    diagnostic_event = {
        "id": 12, "run_id": 7, "event_type": "diagnostic.observation", "stage": "twofa",
        "created_at": "2026-12-02T00:00:01+00:00", "message": "观察阶段",
        "detail": {"step_state": "failed", "raw_stage": "twofa", "diagnostic": observation()},
    }
    for status in ("running", "failed"):
        run = {"status": status, "progress_stage": "password", "error_message": "旧错误"}
        baseline = build_progress_snapshot(8, 7, "account_setup", run, [stage_event])
        actual = build_progress_snapshot(8, 7, "account_setup", run, [stage_event, diagnostic_event])
        assert actual == baseline


def test_observation_only_uses_bound_writer_without_cancellation_or_stage_changes():
    wanted = observation()
    writes = []

    def write(**values):
        writes.append(values)
        return {"id": 14}

    with run_log.stage_context("password", task_id=8, run_id=7), \
         patch.object(runtime, "check_cancelled") as cancellation, \
         runtime.operation_context(runtime.CancellationToken(7, "fixture", lambda *_: False), observer=write):
        before = run_log.current_context()
        event = runtime.record_account_setup_observation(task_id=0, stage="twofa",
                                                         message="检查已有激活状态", diagnostic=wanted)
        assert run_log.current_context() == before
    assert event == {"id": 14}
    assert writes == [{"stage": "twofa", "message": "检查已有激活状态", "diagnostic": wanted}]
    cancellation.assert_not_called()


def test_observation_failure_leaves_original_business_result_and_exception_unchanged(caplog):
    def write(**_):
        raise OSError("模拟观察写入失败")

    def business(error=None):
        calls.append("请求")
        runtime.record_account_setup_observation(task_id=0, stage="twofa", message="观察", diagnostic=observation())
        if error:
            raise error
        calls.append("保存")
        return "原结果"

    calls = []
    with runtime.operation_context(runtime.CancellationToken(7, "fixture", lambda *_: False), observer=write):
        assert business() == "原结果"
        original = LookupError("原业务异常")
        with pytest.raises(LookupError) as caught:
            business(original)
    assert caught.value is original
    assert calls == ["请求", "保存", "请求"]
    assert "task_diagnostic_observation_write_failed" in caplog.text


@pytest.mark.parametrize("entry", ["context", "legacy"])
@pytest.mark.parametrize("bad", [
    {"未经登记": {"content": "未授权字段"}},
    {"primary": {"evidence": {"refs": [{"kind": "event", "summary": "诊" * 200}] * 110}}},
])
def test_direct_observation_writers_insert_only_validated_diagnostic(entry, bad):
    from core.storage.operations import common, observations

    connection = MagicMock()
    connection.__enter__.return_value = connection
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = {"id": 14, "log_file": None}
    with patch.object(common, "_connect", return_value=connection):
        if entry == "context":
            event = context().record_observation(stage="twofa", message="观察", diagnostic=bad)
        else:
            event = observations.record_legacy_observation(8, stage="twofa", message="观察", diagnostic=bad)
    assert event["id"] == 14
    detail_json = cursor.execute.call_args.args[1][-1]
    assert len(detail_json.encode("utf-8")) < 1024
    diagnostic = json.loads(detail_json)["diagnostic"]
    assert diagnostic["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert "未经登记" not in diagnostic


def test_native_observation_without_bound_writer_reports_diagnostic_gap(caplog):
    token = runtime.CancellationToken(7, "fixture", lambda *_: False)
    with runtime.operation_context(token), patch.object(runtime, "check_cancelled") as cancellation:
        result = runtime.record_account_setup_observation(task_id=0, stage="twofa", message="观察",
                                                          diagnostic=observation())
    assert result is None
    cancellation.assert_not_called()
    assert "task_diagnostic_observation_writer_missing" in caplog.text
