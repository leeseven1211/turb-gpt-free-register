"""只对精确原生正常终态聚合，按原位置返回真实回执。"""
from dataclasses import FrozenInstanceError
from threading import Event, Lock, current_thread
from time import monotonic
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations.settlement_contracts import OperationSettlementPending
from tests.operations.terminal_submit_batch_support import batch_queue, Calls, receipt, require_pair, wait_until


def test_native_submit_is_frozen_and_scalar_contract_is_unchanged(batch_queue):
    env, item = batch_queue, batch_queue.make(1)
    with pytest.raises((FrozenInstanceError, AttributeError)):
        item._submit.domain = None
    assert item._submit(item.intent, monotonic() + 1) == receipt(item.intent)
    env.scalar.assert_called_once()


def test_native_hints_do_not_follow_later_mutation_of_claimed_run(batch_queue):
    item = batch_queue.make(1)
    before = item._submit.batch_id, item._submit.account_id
    item.execution.claimed_run.update(batch_id=999, account_id=888)
    assert (item._submit.batch_id, item._submit.account_id) == before


def test_operation_context_constructs_exact_native_submit_for_registered_execution(batch_queue, monkeypatch):
    from core.operations import settlement, task_gateway
    from core.operations.operation_context import OperationHandlerContext

    env, item, seen = batch_queue, batch_queue.make(1), []
    monkeypatch.setattr(task_gateway, '_current_settlement_execution', lambda *args: item.execution)
    def settle(execution, intent, submit):
        assert execution is item.execution
        seen.append(submit)
        return receipt(intent)
    monkeypatch.setattr(settlement, 'settle', settle)
    context = OperationHandlerContext(item.execution.claimed_run, execution_id=item.execution.execution_id)
    lease = SimpleNamespace(released=False, scope_kind='final', token='lease-1', scope_id='scope-1',
                            generation=1, state='held', run_id=1, account_id=1001,
                            resource_family='openai_interactive')
    context._lease, context._leases = lease, [lease]
    lease.mark_release_confirmed = Mock()
    result = context._submit_transition(kind='terminal', payload={'status': 'success'})
    assert result['actual_result']['status'] == 'success'
    assert len(seen) == 1 and type(seen[0]) is env.native
    assert seen[0].domain == item.execution.settlement_domain
    assert seen[0].eligible(context._settlement_intent)
    lease.mark_release_confirmed.assert_called_once()


@pytest.mark.parametrize('shape', ['custom', 'subclass', 'remote', 'registration', 'diagnostic', 'failure', 'ordinary'])
def test_only_exact_native_normal_terminal_enters_queue(batch_queue, shape):
    env = batch_queue
    changes = {'data': {'bulk_target_round_id': 2001, 'remote_intent': {}}} if shape == 'remote' else {}
    if shape == 'registration':
        changes = {'source_system': 'registration'}
    if shape == 'ordinary':
        changes = {'data': {}}
    payload = {'status': 'failed'} if shape == 'failure' else {'status': 'success'}
    if shape == 'diagnostic':
        payload['diagnostic'] = None
    item = env.make(1, changes=changes, payload=payload)
    if shape == 'custom':
        item._submit = Mock(side_effect=lambda intent, deadline: receipt(intent))
    if shape == 'subclass':
        class Derived(env.native):
            pass
        item._submit = Derived(**vars(item._submit))
    assert env.queue.submit(env.owner, item, deadline=monotonic() + 1) == receipt(item.intent)
    env.storage.assert_not_called()


def test_single_caller_uses_original_scalar_in_same_caller_with_same_intent_and_deadline(batch_queue):
    env, item = batch_queue, batch_queue.make(1)
    caller, observed, deadline = current_thread().ident, [], monotonic() + 1
    def scalar(intent, **kwargs):
        observed.append((current_thread().ident, intent, kwargs['deadline'], kwargs['domain']))
        assert env.queue.runtime_counts(env.owner) == {'queued': 0, 'inflight': 1, 'leaders': 1}
        with env.owner._LOCK:
            assert env.queue.verify(env.owner)
        return receipt(intent)
    env.scalar.side_effect = scalar
    started = monotonic()
    assert env.queue.submit(env.owner, item, deadline=deadline) == receipt(item.intent)
    assert monotonic() - started < .2
    assert observed == [(caller, item.intent, deadline, item._submit.domain)]
    assert observed[0][1] is item.intent
    assert env.queue.runtime_counts(env.owner) == {'queued': 0, 'inflight': 0, 'leaders': 0}
    env.storage.assert_not_called()
    env.scalar.assert_called_once()


def test_two_singleton_scalars_can_remain_inflight_without_holding_each_other_lane(batch_queue):
    env, entered, resume, observed = batch_queue, [Event(), Event()], Event(), []
    lock = Lock()
    def scalar(intent, **kwargs):
        index = intent.origin['run_id'] - 1
        with lock:
            observed.append((intent, kwargs['deadline'], current_thread().ident))
        entered[index].set()
        assert resume.wait(2)
        return receipt(intent)
    env.scalar.side_effect = scalar
    first, second = env.make(1), env.make(2)
    deadlines = [monotonic() + 2, monotonic() + 2]
    calls = Calls().start(env.queue, env.owner, [first], deadlines=deadlines[:1])
    assert entered[0].wait(1)
    calls.start(env.queue, env.owner, [second], deadlines=deadlines[1:])
    try:
        assert entered[1].wait(1)
        assert not calls.results and not calls.errors
        assert env.queue.runtime_counts(env.owner) == {'queued': 0, 'inflight': 2, 'leaders': 2}
        assert first.inflight and second.inflight
    finally:
        resume.set()
        calls.join()
    assert not calls.errors
    assert {intent.transition_id for intent, _, _ in observed} == {'transition-1', 'transition-2'}
    assert all(intent is (first if intent.origin['run_id'] == 1 else second).intent
               for intent, _, _ in observed)
    assert {deadline for _, deadline, _ in observed} == set(deadlines)
    assert {thread for _, _, thread in observed} == {thread.ident for thread in calls.threads}
    env.storage.assert_not_called()


def test_full_waiting_queue_takes_at_most_eight_and_yields_after_each_group(batch_queue, monkeypatch):
    env, entered, resume, lock = batch_queue, Event(), Event(), Lock()
    groups, leaders = [], []
    monkeypatch.setattr(env.queue, '_MAX_ACTIVE_GROUPS', 1)
    require_pair(env, monkeypatch)
    def storage(intents, **kwargs):
        with lock:
            groups.append(tuple(intent.origin['run_id'] for intent in intents))
            leaders.append(current_thread().ident)
            first = len(groups) == 1
        if first:
            entered.set()
            assert resume.wait(2)
        return tuple({'receipt': receipt(intent)} for intent in intents)
    env.storage.side_effect = storage
    callers = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)])
    assert entered.wait(1)
    others = [env.make(index) for index in range(3, 19)]
    callers.start(env.queue, env.owner, others)
    wait_until(lambda: env.queue.runtime_counts(env.owner)['queued'] == len(others))
    with env.owner._LOCK:
        assert env.queue.verify(env.owner)
    resume.set()
    callers.join()
    assert not callers.errors and len(callers.results) == 18
    assert all(2 <= len(group) <= 8 for group in groups)
    assert any(len(group) == 8 for group in groups)
    assert len(set(leaders)) > 1
    assert sorted(value for group in groups for value in group) == list(range(1, 19))
    assert set(leaders) <= {thread.ident for thread in callers.threads}
    env.scalar.assert_not_called()


def test_different_domains_batches_or_accounts_never_share_one_group(batch_queue, monkeypatch):
    from tests.operations.settlement_coordinator_support import domain_for
    env = batch_queue
    items = [env.make(1), env.make(2, batch=11), env.make(3, domain=domain_for('second_lane')),
             env.make(4, account=1001), env.make(5), env.make(6, batch=11),
             env.make(7, domain=domain_for('second_lane'))]
    require_pair(env, monkeypatch)
    metadata = {item.intent.transition_id: item._submit for item in items}
    groups = []
    def storage(intents, **kwargs):
        groups.append(intents)
        return tuple({'receipt': receipt(intent)} for intent in intents)
    env.storage.side_effect = storage
    calls = Calls().start(env.queue, env.owner, items).join()
    assert not calls.errors and len(calls.results) == len(items)
    assert len(groups) == 3
    for intents in groups:
        submits = [metadata[intent.transition_id] for intent in intents]
        assert len({submit.domain for submit in submits}) == 1
        assert len({submit.batch_id for submit in submits}) == 1
        assert len({submit.account_id for submit in submits}) == len(submits)


@pytest.mark.parametrize('malformed', ['short', 'mixed', 'wrong_identity'])
def test_all_outcomes_are_validated_before_any_receipt_is_published(batch_queue, malformed, monkeypatch):
    env, entered, resume = batch_queue, Event(), Event()
    require_pair(env, monkeypatch)
    def storage(intents, **kwargs):
        entered.set()
        assert resume.wait(2)
        rows = [{'receipt': receipt(intent)} for intent in intents]
        if malformed == 'short':
            return ()
        if malformed == 'mixed':
            rows[0]['fallback'] = True
        else:
            rows[-1]['receipt']['transition_id'] = 'wrong'
        return tuple(rows)
    env.storage.side_effect = storage
    calls = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)])
    assert entered.wait(1)
    resume.set()
    calls.join()
    assert not calls.results
    assert calls.errors and all(isinstance(error, OperationSettlementPending) for error in calls.errors.values())
    env.scalar.assert_not_called()


def test_scalar_fallback_runs_in_its_own_caller_and_does_not_delay_other_ack(batch_queue, monkeypatch):
    env, scalar_entered, resume = batch_queue, Event(), Event()
    scalar_threads = []
    require_pair(env, monkeypatch)
    def storage(intents, **kwargs):
        return tuple({'fallback': True} if intent.origin['run_id'] == 1 else {'receipt': receipt(intent)}
                     for intent in intents)
    def scalar(intent, **kwargs):
        scalar_threads.append(current_thread().ident)
        scalar_entered.set()
        assert resume.wait(2)
        return receipt(intent)
    env.storage.side_effect, env.scalar.side_effect = storage, scalar
    calls = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)])
    try:
        assert scalar_entered.wait(1)
        wait_until(lambda: 'transition-2' in calls.results)
        assert 'transition-1' not in calls.results
    finally:
        resume.set()
        calls.join()
    assert not calls.errors
    assert scalar_threads == [calls.threads[0].ident]
