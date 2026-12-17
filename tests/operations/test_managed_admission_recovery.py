"""不明提交仅由原域取证，恢复只登记和未启动补偿，保留其他门禁。"""
from unittest.mock import Mock
from types import SimpleNamespace

import pytest

from core.operations import concurrency_admission_batch as batch, managed_admission_recovery as recovery
from core.operations import settlement, task_gateway
from core.operations.concurrency_policy import ConcurrencyStoreUnavailable
from core.operations.settlement_contracts import OperationSettlementPending, seal_intent
from core.storage.operations import admission_work
from tests.operations.managed_admission_support import arguments, context, environment


def hold(environment, monkeypatch):
    settlement.register_execution.side_effect = RuntimeError("合成登记失败")
    with pytest.raises(ConcurrencyStoreUnavailable):
        batch.admit_managed_many(arguments(), worker_pid=1)
    settlement.register_execution.side_effect = None
    monkeypatch.setattr(task_gateway, "rollback_admission", Mock())
    return next(iter(recovery._PENDING.values()))


def retry_ready():
    for entry in recovery._PENDING.values():
        entry.next_attempt = 0


def test_no_pending_does_not_touch_storage_or_compensation(environment, monkeypatch):
    resolver = Mock(side_effect=AssertionError("不应读取数据库"))
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", resolver)
    assert recovery.resolve_pending() == 0
    resolver.assert_not_called()


def test_committed_registration_recovery_hands_all_contexts_before_any_rollback(environment, monkeypatch):
    hold(environment, monkeypatch)
    sequence = []
    settlement.register_execution.side_effect = lambda execution, ticket: sequence.append(("register", execution.permit_id))
    task_gateway.rollback_admission.side_effect = lambda execution, **kwargs: sequence.append(("rollback", execution.permit_id))
    assert recovery.resolve_pending() == 1
    assert sequence == [(kind, f"permit-{index}") for kind in ("register", "rollback") for index in (1, 2, 3)]
    assert recovery.runtime_counts() == {"pending": 0, "inflight": 0}
    assert environment.gate.is_open()


def test_unknown_stays_closed_until_original_transaction_is_resolved(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    entry.committed = False

    def pending(*args, **kwargs):
        assert recovery.runtime_counts() == {"pending": 1, "inflight": 1}
        assert not environment.gate.is_open()
        return {"state": "pending", "reason": "original_transaction_busy"}
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", pending)
    before = settlement.register_execution.call_count
    assert recovery.resolve_pending() == 0
    assert recovery.status_pending() == 1
    assert settlement.register_execution.call_count == before
    task_gateway.rollback_admission.assert_not_called()
    retry_ready()
    settlement.register_execution.reset_mock()
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", lambda *args, **kwargs: {"state": "committed"})
    assert recovery.resolve_pending() == 1
    assert task_gateway.rollback_admission.call_count == 3
    assert batch.admit_managed_many(arguments(1), worker_pid=1)[0]["admission"].admitted


def test_aborted_clears_only_owned_gate_and_never_compensates(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    entry.committed = False
    environment.gate.block("settlement_registration")
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", lambda *args, **kwargs: {"state": "aborted"})
    before = settlement.register_execution.call_count
    assert recovery.resolve_pending() == 1
    assert settlement.register_execution.call_count == before
    task_gateway.rollback_admission.assert_not_called()
    assert environment.gate.reasons() == ("settlement_registration",)
    monkeypatch.setattr(batch.permit_lifecycle, "admission_registration_failed", lambda: True)
    assert batch.admit_managed_many(arguments(1), worker_pid=1)[0]["admission"].blocked_by == ("settlement_registration",)


def test_partial_compensation_retries_only_unfinished_contexts_without_resolving_again(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    task_gateway.rollback_admission.side_effect = [None, RuntimeError("合成移交失败")]
    assert recovery.resolve_pending() == 0
    assert entry.completed == {"permit-1"}
    retry_ready()
    settlement.register_execution.reset_mock()
    task_gateway.rollback_admission.reset_mock(side_effect=True)
    resolver = Mock(side_effect=AssertionError("已确认提交不再重取证"))
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", resolver)
    assert recovery.resolve_pending() == 1
    assert [call.args[0].permit_id for call in task_gateway.rollback_admission.call_args_list] == ["permit-2", "permit-3"]
    assert [call.args[0].permit_id for call in settlement.register_execution.call_args_list] == ["permit-2", "permit-3"]
    resolver.assert_not_called()


def test_context_construction_failure_remains_recoverable(environment, monkeypatch):
    hold(environment, monkeypatch)
    entry = next(iter(recovery._PENDING.values()))
    entry.contexts.clear()
    monkeypatch.setattr(batch, "_make_context", Mock(side_effect=RuntimeError("合成构造失败")))
    assert recovery.resolve_pending() == 0
    task_gateway.rollback_admission.assert_not_called()
    assert recovery.status_pending() == 1
    retry_ready()
    monkeypatch.setattr(batch, "_make_context", context)
    assert recovery.resolve_pending() == 1
    assert task_gateway.rollback_admission.call_count == 3


def test_unknown_full_result_indices_preserve_rejected_prefix(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    entry.committed = False
    entry.results = ({"blocked_by": ["account_busy"]}, entry.results[1], {"attempted": False})
    entry.contexts.clear()
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", lambda *args, **kwargs: {"state": "committed"})
    settlement.register_execution.reset_mock()
    assert recovery.resolve_pending() == 1
    constructed = settlement.register_execution.call_args.args[0]
    assert constructed.execution_key == "operation_run:2"
    assert constructed.permit_id == "permit-2"
    task_gateway.rollback_admission.assert_called_once()


def test_exact_released_rollback_proof_never_reregisters_retired_ticket(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    entry.committed = False
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", lambda *args, **kwargs: {
        "state": "committed", "compensated_permit_ids": ("permit-1",)})
    settlement.register_execution.reset_mock()
    assert recovery.resolve_pending() == 1
    assert [call.args[0].permit_id for call in settlement.register_execution.call_args_list] == ["permit-2", "permit-3"]


def test_pending_rollback_already_accepted_by_registry_does_not_reregister_retired_context(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    handed_off = {}

    def rollback(execution, **kwargs):
        intent = seal_intent(kind="defer", origin=execution.settlement_ticket,
                             payload={"subtype": "unstarted_rollback"})
        execution._gateway_rollback_intent = intent
        handed_off[execution.permit_id] = SimpleNamespace(execution=execution, intent=intent,
                                                        callback_exited=True, release_requested=True,
                                                        _callback_started=False, callback_active=False)
        raise OperationSettlementPending("结算等待重试，原责任已接管")
    monkeypatch.setattr(task_gateway, "rollback_admission", rollback)
    monkeypatch.setattr(settlement, "responsibility", lambda execution: handed_off.get(execution.permit_id))
    assert recovery.resolve_pending() == 1
    assert entry.completed == {"permit-1", "permit-2", "permit-3"}
    assert recovery.status_pending() == 0


def test_expired_drain_budget_keeps_pending_without_starting_storage(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    entry.committed = False
    resolver = Mock()
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", resolver)
    assert recovery.resolve_pending(deadline=0) == 0
    assert recovery.runtime_counts() == {"pending": 1, "inflight": 0}
    assert not environment.gate.is_open()
    resolver.assert_not_called()


def test_resolver_store_failure_preserves_raw_and_waits_for_retry(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    entry.committed = False
    original = entry.results
    monkeypatch.setattr(admission_work, "resolve_managed_admission_outcome", Mock(side_effect=RuntimeError("合成存储不可用")))
    assert recovery.resolve_pending() == 0
    assert entry.results is original
    assert recovery.runtime_counts() == {"pending": 1, "inflight": 0}
    task_gateway.rollback_admission.assert_not_called()


def test_fallback_legacy_context_uses_original_rollback_without_settlement_registration(environment, monkeypatch):
    entry = hold(environment, monkeypatch)
    original = next(iter(entry.contexts.values()))
    original.settlement_ticket = None
    original.settlement_domain = None
    entry.contexts = {original.permit_id: original}
    entry.results = entry.results[:1]
    entry.requests = entry.requests[:1]
    settlement.register_execution.reset_mock()
    assert recovery.resolve_pending() == 1
    settlement.register_execution.assert_not_called()
    task_gateway.rollback_admission.assert_called_once_with(original, reason="batch_admission_recovery",
                                                           deadline=task_gateway.rollback_admission.call_args.kwargs["deadline"])
