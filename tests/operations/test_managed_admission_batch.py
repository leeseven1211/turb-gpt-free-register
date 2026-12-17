"""集合提交后先完整登记，构造和登记故障必须保留原责任。"""
from unittest.mock import Mock

import pytest

from core.operations import concurrency_admission_batch as batch, managed_admission_recovery as recovery
from core.operations import operation_run_admission, settlement
from core.operations.concurrency_policy import ConcurrencyStoreUnavailable
from core.operations.execution_context import AdmissionResult
from core.storage.operations import admission_work
from tests.operations.managed_admission_support import arguments, context, environment, result


def test_success_returns_original_order_after_all_contexts_are_registered(environment):
    results = batch.admit_managed_many(arguments(), worker_pid=1)
    assert [item["admission"].context.permit_id for item in results] == ["permit-1", "permit-2", "permit-3"]
    assert settlement.register_execution.call_count == 3
    assert recovery.status_pending() == 0


@pytest.mark.parametrize("count", [0, 65])
def test_rejects_non_finite_group_before_storage(environment, monkeypatch, count):
    storage = Mock()
    monkeypatch.setattr(admission_work, "try_admit_managed_many", storage)
    with pytest.raises(ValueError):
        batch.admit_managed_many(arguments(count), worker_pid=1)
    storage.assert_not_called()


def test_denied_soft_tail_and_fallback_are_kept_at_original_positions(environment, monkeypatch):
    def storage(requests, **kwargs):
        kwargs["prepare_policies"](environment.work, (0,))
        return [{"blocked_by": ["fairness_turn"]}, {"blocked_by": [], "attempted": False},
                {"blocked_by": [], "attempted": False, "fallback": True}]
    monkeypatch.setattr(admission_work, "try_admit_managed_many", storage)
    results = batch.admit_managed_many(arguments(), worker_pid=1)
    assert [item["admission"].blocked_by for item in results] == [("fairness_turn",), (), ()]
    assert results[1]["attempted"] is False
    assert results[2]["fallback"] is True
    settlement.register_execution.assert_not_called()


@pytest.mark.parametrize("stage", ["construct", "register"])
def test_post_commit_failure_holds_whole_group_and_closes_only_its_gate(environment, monkeypatch, stage):
    if stage == "construct":
        def construct(raw, request, scopes):
            if raw["permit_id"] == "permit-2":
                raise RuntimeError("合成构造错误")
            return context(raw, request, scopes)
        monkeypatch.setattr(batch, "_make_context", construct)
    else:
        settlement.register_execution.side_effect = [None, RuntimeError("合成登记错误")]
    mark = Mock()
    monkeypatch.setattr(batch.permit_lifecycle, "mark_admission_registration_failed", mark)
    with pytest.raises(ConcurrencyStoreUnavailable) as raised:
        batch.admit_managed_many(arguments(), worker_pid=1)
    assert len(raised.value.admission_results) == 3
    assert len(raised.value.execution_contexts) == (1 if stage == "construct" else 3)
    pending = next(iter(recovery._PENDING.values()))
    assert pending.committed
    assert len(pending.requests) == len(pending.results) == 3
    assert environment.gate.reasons() == ("managed_admission_pending",)
    assert recovery.runtime_counts() == {"pending": 1, "inflight": 0}
    mark.assert_not_called()


def test_unknown_commit_preserves_full_raw_without_registering_or_guessing(environment, monkeypatch):
    def storage(requests, **kwargs):
        kwargs["prepare_policies"](environment.work, (0, 1, 2))
        failure = RuntimeError("合成提交失联")
        failure.admission_results = tuple(result(request) for request in requests)
        failure.commit_uncertain = True
        failure.settlement_domain = "original-domain"
        raise failure
    monkeypatch.setattr(admission_work, "try_admit_managed_many", storage)
    with pytest.raises(ConcurrencyStoreUnavailable):
        batch.admit_managed_many(arguments(), worker_pid=1)
    pending = next(iter(recovery._PENDING.values()))
    assert pending.committed is False
    assert pending.domain == "original-domain"
    assert len(pending.results) == 3
    settlement.register_execution.assert_not_called()


def test_last_of_sixty_four_registration_failures_preserves_the_whole_group(environment):
    settlement.register_execution.side_effect = [None] * 63 + [RuntimeError("合成末项登记错误")]
    with pytest.raises(ConcurrencyStoreUnavailable) as raised:
        batch.admit_managed_many(arguments(64), worker_pid=1)
    pending = next(iter(recovery._PENDING.values()))
    assert len(raised.value.admission_results) == len(raised.value.execution_contexts) == 64
    assert pending.committed and len(pending.requests) == len(pending.results) == 64
    assert environment.gate.reasons() == ("managed_admission_pending",)


@pytest.mark.parametrize("fatal_type", [KeyboardInterrupt, SystemExit])
def test_fatal_last_registration_preserves_all_sixty_four_and_reraises_original(environment, fatal_type):
    fatal = fatal_type("合成末项登记中断")
    settlement.register_execution.side_effect = [None] * 63 + [fatal]
    with pytest.raises(fatal_type) as raised:
        batch.admit_managed_many(arguments(64), worker_pid=1)
    assert raised.value is fatal
    assert settlement.register_execution.call_count == 64
    assert len(fatal.admission_results) == len(fatal.execution_contexts) == 64
    pending = next(iter(recovery._PENDING.values()))
    assert pending.committed and len(pending.requests) == len(pending.results) == len(pending.contexts) == 64
    assert set(pending.contexts) == {f"permit-{index}" for index in range(1, 65)}
    assert environment.gate.reasons() == ("managed_admission_pending",)


def test_unknown_sixty_four_commit_keeps_one_original_group(environment, monkeypatch):
    def storage(requests, **kwargs):
        kwargs["prepare_policies"](environment.work, tuple(range(len(requests))))
        failure = RuntimeError("合成整组提交失联")
        failure.admission_results = tuple(result(request) for request in requests)
        failure.commit_uncertain = True
        raise failure
    storage_call = Mock(side_effect=storage)
    monkeypatch.setattr(admission_work, "try_admit_managed_many", storage_call)
    with pytest.raises(ConcurrencyStoreUnavailable):
        batch.admit_managed_many(arguments(64), worker_pid=1)
    pending = next(iter(recovery._PENDING.values()))
    assert len(pending.results) == len(pending.requests) == 64
    assert pending.committed is False
    storage_call.assert_called_once()
    settlement.register_execution.assert_not_called()


def test_scalar_fallback_failure_preserves_already_registered_batch_prefix(environment, monkeypatch):
    raw = result({**arguments(1)[0], "execution_id": "execution"})
    original = context(raw, arguments(1)[0], ())
    monkeypatch.setattr(batch, "admit_managed_many", lambda *args, **kwargs: [
        {"admission": AdmissionResult(original)}, {"admission": AdmissionResult(), "fallback": True}])
    monkeypatch.setattr(operation_run_admission, "admit_operation_run", Mock(side_effect=RuntimeError))
    runs = [{"id": index, "task_type": "plan_check", "batch_id": 12, "data": {}} for index in (1, 2)]
    with pytest.raises(RuntimeError):
        operation_run_admission.admit_operation_runs(runs)
    assert next(iter(recovery._PENDING.values())).contexts == {"permit-1": original}
