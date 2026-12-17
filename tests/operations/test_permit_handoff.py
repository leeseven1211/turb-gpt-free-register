"""组合归还仅跳过持久预读，原本地演员、责任及真实 ACK 仍不可省略。"""
from threading import Event, Thread
from time import monotonic
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import execution_context, permit_handoff, permit_handoff_batch, permit_lifecycle, settlement
from core.operations.execution_context import ExecutionContext
from core.operations.settlement_contracts import SettlementDomain, seal_intent
from tests.operations.settlement_coordinator_support import registry


@pytest.fixture
def handoff(registry, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("本地归还替身用例禁止真实数据库访问")

    monkeypatch.setattr(permit_lifecycle.permits.postgres, "connect", forbidden)
    domain = SettlementDomain("postgresql://handoff.invalid/not-contacted", "test_handoff", "test_handoff", "domain")
    ticket = {"version": 1, "permit_id": "permit", "execution_id": "execution", "ticket_id": "ticket",
              "domain_id": domain.domain_id, "operation_schema": domain.operation_schema,
              "permit_schema": domain.permit_schema, "execution_key": "operation_run:1", "run_id": 1,
              "run_uuid": "run", "task_id": 2, "task_uuid": "task", "owner": {"pid": 1}}
    run = {"id": 1, "run_uuid": "run", "task_id": 2, "task_uuid": "task", "account_id": 3,
           "source_system": "native_operations", "task_type": "plan_check", "resource_family": "openai_interactive",
           "data": {"bulk_target_round_id": 4}}
    context = ExecutionContext("permit", "execution", "operation_run:1", "plan_check", run,
        domain_schema=domain.permit_schema, _domain_url=domain.database_url,
        settlement_ticket=ticket, settlement_domain=domain)
    item = settlement.register_execution(context, ticket)
    item.intent = seal_intent(kind="terminal", origin={**ticket, "lease_requirement": "final", "lease_token": "token"},
                              payload={"status": "success"})
    item._receipt = {"transition_id": item.intent.transition_id, "request_digest": item.intent.request_digest,
                     "transition_kind": "terminal", "status": "success", "receipt_id": 5,
                     "receipt_uuid": "receipt-uuid", "actual_digest": "actual-digest"}
    item._leases.append((SimpleNamespace(token="token", _state="release_confirmed"), "final"))
    cleanup = SimpleNamespace(release_confirmed=True)
    item._cleanups.append(settlement._Cleanup(cleanup, "route", True, False))
    item.callback_exited = item.release_requested = True
    item._release_inflight = item._handoff_release_inflight = True
    item._durable_pending = True
    release, clear = Mock(return_value=True), Mock()
    monkeypatch.setattr(settlement, "_HANDOFF_BATCH_STATE", permit_handoff_batch._new_state(), raising=False)
    monkeypatch.setattr(permit_lifecycle.permits, "release", release)
    monkeypatch.setattr(permit_lifecycle.permits, "clear_execution_exit", clear)
    return context, item, release, clear


def test_exact_frozen_actors_can_request_database_proof_while_durable_pending(handoff):
    context, item, release, clear = handoff
    deadline = monotonic() + 1
    assert permit_handoff.actors_ready(context)
    assert permit_handoff.actors_ready_for_ticket(context.settlement_ticket)
    assert permit_lifecycle.release_execution(context, reason="原执行结束", deadline=deadline, handoff=True)
    release.assert_called_once_with("permit", "execution", reason="原执行结束", schema=context.domain_schema,
        database_url=context._domain_url, settlement_verified=True, deadline=deadline,
        handoff_ticket=context.settlement_ticket)
    assert context.released and context._stop.is_set()
    clear.assert_called_once_with("permit", "execution")
    assert item._durable_pending and not item.released
    assert item._release_inflight and item._handoff_release_inflight
    assert not item._handoff_release_pending


def test_real_blocking_result_retains_original_responsibility_and_pending_state(handoff):
    context, item, release, clear = handoff
    release.return_value = False
    expected = set(settlement._EXPECTED)
    assert not permit_lifecycle.release_execution(context, handoff=True)
    assert not context.released and not context._stop.is_set()
    assert item._durable_pending and settlement._EXPECTED == expected
    assert context._permit_release_error_code == ""
    assert not item._handoff_release_pending
    clear.assert_not_called()


def test_unexpected_truthy_storage_result_is_not_a_release_ack(handoff):
    context, item, release, clear = handoff
    release.return_value = {"released": True}
    assert not permit_lifecycle.release_execution(context, handoff=True)
    assert not context.released and not context._stop.is_set() and item._durable_pending
    assert item._handoff_release_pending and context._permit_release_error_code
    clear.assert_not_called()


def test_unknown_commit_ack_keeps_exact_ticket_until_database_replay_confirms(handoff):
    context, item, release, clear = handoff
    release.side_effect = [OSError("模拟提交应答丢失"), True]
    expected = set(settlement._EXPECTED)
    assert not permit_lifecycle.release_execution(context, handoff=True)
    assert context._permit_release_error_code and not context.released
    assert item._handoff_release_pending
    assert item._durable_pending and settlement._EXPECTED == expected
    clear.assert_not_called()
    assert permit_lifecycle.release_execution(context, handoff=True)
    assert release.call_count == 2
    assert all(call.kwargs["handoff_ticket"] == context.settlement_ticket for call in release.call_args_list)
    assert context._permit_release_error_code == ""
    assert not item._handoff_release_pending
    clear.assert_called_once()


def test_unknown_ack_local_not_ready_cannot_clear_the_pending_freeze(handoff):
    context, item, release, _ = handoff
    item._handoff_release_pending = True
    item._resource_mutations = 1
    context._permit_release_error_code = "previous_error"
    assert not permit_lifecycle.release_execution(context, handoff=True)
    assert item._handoff_release_pending and item._handoff_release_inflight
    assert context._permit_release_error_code == "settlement_permit_unconfirmed"
    release.assert_not_called()


def test_unknown_ack_can_confirm_exact_release_despite_retained_scope_read_error(handoff):
    context, item, release, _ = handoff
    item._handoff_release_pending = True
    item._scope_error = "settlement_storage_unavailable"
    assert permit_handoff.actors_ready(context)
    assert permit_handoff.actors_ready_for_ticket(context.settlement_ticket)
    assert permit_lifecycle.release_execution(context, handoff=True)
    release.assert_called_once()
    assert item._scope_error == "settlement_storage_unavailable"
    assert not item._handoff_release_pending and context.released


@pytest.mark.parametrize("error", [KeyboardInterrupt(), SystemExit(1)])
def test_storage_control_signal_preserves_unknown_outcome_and_original_freeze(handoff, error):
    context, item, release, clear = handoff
    release.side_effect = error
    with pytest.raises(type(error)):
        permit_lifecycle.release_execution(context, handoff=True)
    assert item._handoff_release_pending and item._handoff_release_inflight and item._release_inflight
    assert not context.released and not context._stop.is_set() and item._durable_pending
    assert context._permit_release_error_code == "settlement_permit_unconfirmed"
    clear.assert_not_called()


def test_unknown_ack_renewal_not_ready_preserves_pending_until_exact_active_proof(handoff):
    context, item, release, _ = handoff
    item._handoff_release_pending = True
    context._permit_renewal = SimpleNamespace(release=Mock(return_value=False))
    assert not permit_lifecycle.release_execution(context, handoff=True)
    assert item._handoff_release_pending and context._permit_release_error_code == "settlement_permit_unconfirmed"
    release.assert_not_called()
    context._permit_renewal.release.return_value = True
    release.return_value = False
    assert not permit_lifecycle.release_execution(context, handoff=True)
    assert not item._handoff_release_pending and context._permit_release_error_code == ""
    assert not context.released


def test_definite_local_rejection_clears_stale_error_without_inventing_pending(handoff):
    context, item, release, _ = handoff
    context._permit_release_error_code = "previous_error"
    item.callback_active = True
    assert not permit_lifecycle.release_execution(context, handoff=True)
    assert not item._handoff_release_pending and context._permit_release_error_code == ""
    release.assert_not_called()


@pytest.mark.parametrize("field,value", [
    ("callback_active", True), ("callback_exited", False), ("release_requested", False), ("inflight", True),
    ("_release_inflight", False), ("_handoff_release_inflight", False), ("_resource_mutations", 1),
    ("_disposition", {"kind": "superseded"}), ("_reconcile_required", True), ("_scope_error", "unproved"),
    ("_blocked_error", "blocked"), ("error_code", "failed"),
])
def test_unfrozen_or_unconfirmed_original_never_enters_database(handoff, field, value):
    context, item, release, _ = handoff
    setattr(item, field, value)
    assert not permit_handoff.actors_ready(context)
    assert not permit_lifecycle.release_execution(context, handoff=True)
    release.assert_not_called()
    assert not context.released and item._durable_pending


def test_new_actor_and_live_lease_thread_keep_release_closed(handoff):
    context, item, release, _ = handoff
    actor = item._cleanups[0].handle
    actor.release_confirmed = False
    assert not permit_lifecycle.release_execution(context, handoff=True)
    actor.release_confirmed = True
    finish = Event()
    thread = Thread(target=lambda: finish.wait(2))
    item._leases[0][0]._heartbeat_thread = thread
    thread.start()
    try:
        assert not permit_lifecycle.release_execution(context, handoff=True)
        release.assert_not_called()
    finally:
        finish.set()
        thread.join(1)
    assert permit_lifecycle.release_execution(context, handoff=True)


def test_permit_renewal_must_really_join_even_after_other_local_actors_confirm(handoff, monkeypatch):
    context, _, release, _ = handoff
    finish, stop = Event(), Event()
    thread = Thread(target=lambda: finish.wait(2))
    renewal = permit_lifecycle._PermitRenewal(context, stop, thread)
    context._permit_renewal = renewal
    monkeypatch.setattr(permit_lifecycle, "_PERMIT_RENEWALS", {renewal.identity: renewal})
    renewal.start()
    try:
        assert not permit_lifecycle.release_execution(context, deadline=monotonic() + .01, handoff=True)
        assert stop.is_set() and thread.is_alive() and not renewal.release_confirmed
        release.assert_not_called()
    finally:
        finish.set()
        thread.join(1)
    assert permit_lifecycle.release_execution(context, deadline=monotonic() + 1, handoff=True)
    assert renewal.release_confirmed and not permit_lifecycle._PERMIT_RENEWALS


def test_exact_context_ticket_and_receipt_cannot_be_replaced(handoff):
    context, item, release, _ = handoff
    foreign = ExecutionContext("permit", "execution", "operation_run:1", "plan_check", context.claimed_run,
        domain_schema=context.domain_schema, _domain_url=context._domain_url,
        settlement_ticket=context.settlement_ticket, settlement_domain=context.settlement_domain)
    assert not permit_handoff.actors_ready(foreign)
    assert not permit_handoff.actors_ready_for_ticket({**item.ticket, "ticket_id": "other"})
    assert not permit_handoff.actors_ready_for_ticket({**item.ticket, "owner": {"pid": True}})
    item._receipt = {**item._receipt, "request_digest": "other"}
    assert not permit_lifecycle.release_execution(context, handoff=True)
    release.assert_not_called()


def test_storage_receipt_fingerprint_must_equal_original_local_ack(handoff):
    context, item, _, _ = handoff
    receipt = {key: item._receipt[key] for key in
               ("receipt_uuid", "transition_id", "request_digest", "actual_digest")}
    receipt["id"] = item._receipt["receipt_id"]
    assert permit_handoff.actors_ready_for_ticket(context.settlement_ticket, receipt=receipt)
    for key in receipt:
        value = 6 if key == "id" else "other"
        assert not permit_handoff.actors_ready_for_ticket(context.settlement_ticket, receipt={**receipt, key: value})
    assert not permit_handoff.actors_ready_for_ticket(context.settlement_ticket, receipt={**receipt, "id": True})


def test_context_release_lock_uses_original_deadline(handoff):
    context, _, release, _ = handoff
    entered, finish = Event(), Event()
    def hold():
        with context._release_lock:
            entered.set()
            assert finish.wait(2)
    thread = Thread(target=hold)
    thread.start()
    try:
        assert entered.wait(.5)
        assert not permit_lifecycle.release_execution(context, deadline=monotonic() + .01, handoff=True)
        release.assert_not_called()
    finally:
        finish.set()
        thread.join(1)


def test_default_release_routes_to_original_implementation(handoff, monkeypatch):
    context, _, release, _ = handoff
    original = Mock(return_value=True)
    monkeypatch.setattr(permit_lifecycle, "_release_execution_locked", original)
    assert permit_lifecycle.release_execution(context)
    original.assert_called_once_with(context, reason="worker_exit", deadline=None)
    release.assert_not_called()


def test_release_adapter_only_passes_handoff_ticket_when_explicit(handoff, monkeypatch):
    context, _, _, _ = handoff
    release = Mock(return_value=True)
    monkeypatch.setattr(execution_context.permits, "release", release)
    execution_context.release_permit("permit", "execution")
    assert "handoff_ticket" not in release.call_args.kwargs
    execution_context.release_permit("permit", "execution", handoff_ticket=context.settlement_ticket)
    assert release.call_args.kwargs["handoff_ticket"] is context.settlement_ticket
