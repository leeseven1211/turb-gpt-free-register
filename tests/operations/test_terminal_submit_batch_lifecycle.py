"""原调用线程持有选中责任直到真实I/O退出，异常不遗留等待者。"""
from threading import Event, Lock
from time import monotonic, sleep

import pytest

from core.operations.settlement_contracts import (
    OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending,
)
from tests.operations.terminal_submit_batch_support import batch_queue, Calls, receipt, require_pair, wait_until


def test_queued_deadline_removes_only_waiter_without_detaching_running_group(batch_queue, monkeypatch):
    env, entered, resume = batch_queue, Event(), Event()
    monkeypatch.setattr(env.queue, '_MAX_ACTIVE_GROUPS', 1)
    require_pair(env, monkeypatch)
    def storage(intents, **kwargs):
        entered.set()
        assert resume.wait(2)
        return tuple({'receipt': receipt(intent)} for intent in intents)
    env.storage.side_effect = storage
    calls = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)])
    assert entered.wait(1)
    calls.start(env.queue, env.owner, [env.make(3)], deadlines=[monotonic() + .02])
    try:
        wait_until(lambda: 'transition-3' in calls.errors)
        assert 'transition-1' not in calls.results and 'transition-1' not in calls.errors
        assert env.queue.runtime_counts(env.owner)['queued'] == 0
        assert env.queue.runtime_counts(env.owner)['inflight'] == 2
    finally:
        resume.set()
        calls.join()
    assert {'transition-1', 'transition-2'} <= calls.results.keys()
    assert isinstance(calls.errors['transition-3'], (OperationSettlementPending, TimeoutError))
    env.scalar.assert_not_called()


def test_selected_waiter_keeps_responsibility_after_shutdown_deadline_until_storage_returns(batch_queue, monkeypatch):
    env, entered, resume = batch_queue, Event(), Event()
    require_pair(env, monkeypatch)
    observed = []
    def storage(intents, **kwargs):
        observed.append(tuple(intent.transition_id for intent in intents))
        entered.set()
        assert resume.wait(2)
        return tuple({'receipt': receipt(intent)} for intent in intents)
    env.storage.side_effect = storage
    calls = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)])
    assert entered.wait(1)
    with env.owner._LOCK:
        env.owner._DEADLINE = monotonic() + .01
    sleep(.03)
    try:
        assert not set(observed[0]) & (calls.results.keys() | calls.errors.keys())
        assert any(thread.is_alive() for thread in calls.threads)
        assert env.queue.runtime_counts(env.owner)['inflight'] == len(observed[0])
    finally:
        resume.set()
        calls.join()
    # 未选项允许超时，已经入组的每项必须等真实事务退出。
    assert len(calls.results) == len(observed[0])


def test_stop_rejects_queued_nodes_but_does_not_cancel_already_selected_io(batch_queue, monkeypatch):
    env, entered, resume = batch_queue, Event(), Event()
    monkeypatch.setattr(env.queue, '_MAX_ACTIVE_GROUPS', 1)
    require_pair(env, monkeypatch)
    def storage(intents, **kwargs):
        entered.set()
        assert resume.wait(2)
        return tuple({'receipt': receipt(intent)} for intent in intents)
    env.storage.side_effect = storage
    calls = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)])
    assert entered.wait(1)
    calls.start(env.queue, env.owner, [env.make(3)])
    wait_until(lambda: env.queue.runtime_counts(env.owner)['queued'] == 1)
    with env.owner._LOCK:
        env.owner._STOP = True
    try:
        wait_until(lambda: 'transition-3' in calls.errors)
        assert 'transition-1' not in calls.errors and 'transition-1' not in calls.results
    finally:
        resume.set()
        calls.join()
    assert {'transition-1', 'transition-2'} <= calls.results.keys()


def test_storage_uses_smallest_selected_and_shutdown_deadline(batch_queue, monkeypatch):
    env = batch_queue
    require_pair(env, monkeypatch)
    shortest, shutdown = monotonic() + 1, monotonic() + .8
    with env.owner._LOCK:
        env.owner._DEADLINE = shutdown
    seen = []
    def storage(intents, **kwargs):
        seen.append(kwargs['deadline'])
        return tuple({'receipt': receipt(intent)} for intent in intents)
    env.storage.side_effect = storage
    calls = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)],
                          deadlines=[shortest, shortest + .1]).join()
    assert not calls.errors
    assert seen and all(deadline <= shutdown for deadline in seen)


@pytest.mark.parametrize('kind', ['unknown_commit', 'permission', 'auth', 'unknown_state', 'conflict', 'fenced', 'fatal'])
def test_failed_group_notifies_every_caller_without_sharing_exception_or_fallback(batch_queue, kind, monkeypatch):
    env, lock, observed = batch_queue, Lock(), []
    require_pair(env, monkeypatch)
    class DatabaseFailure(RuntimeError):
        pass
    def fail(intents, **kwargs):
        with lock:
            observed.append(tuple(intent.transition_id for intent in intents))
        if kind == 'fatal':
            raise KeyboardInterrupt('不应复制的私有细节')
        if kind in {'conflict', 'fenced'}:
            raise (OperationSettlementConflict if kind == 'conflict' else OperationSettlementFenced)('私有细节')
        error = DatabaseFailure('不应复制的私有连接详情')
        if kind == 'unknown_commit':
            error.commit_uncertain = True
        else:
            error.sqlstate = {'permission': '42501', 'auth': '28000', 'unknown_state': 'XX999'}[kind]
        raise error
    env.storage.side_effect = fail
    calls = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)]).join()
    assert not calls.results and len(calls.errors) == 2
    assert len({id(error) for error in calls.errors.values()}) == 2
    for group in observed:
        errors = [calls.errors[key] for key in group]
        if kind not in {'conflict', 'fenced', 'unknown_commit'}:
            assert sum('私有' in str(error) for error in errors) == 1
        if kind == 'unknown_commit':
            assert all(isinstance(error, OperationSettlementPending) for error in errors)
            assert not any('私有' in str(error) for error in errors)
        if kind in {'permission', 'auth', 'unknown_state'}:
            assert all(error.sqlstate == {'permission': '42501', 'auth': '28000', 'unknown_state': 'XX999'}[kind]
                       for error in errors)
        if kind in {'conflict', 'fenced'}:
            expected = OperationSettlementConflict if kind == 'conflict' else OperationSettlementFenced
            assert all(isinstance(error, expected if len(group) == 1 else OperationSettlementPending) for error in errors)
        if kind == 'fatal':
            assert sum(isinstance(error, KeyboardInterrupt) for error in errors) == 1
            assert all(isinstance(error, (KeyboardInterrupt, OperationSettlementPending)) for error in errors)
    env.scalar.assert_not_called()


def test_verify_detects_lost_registry_membership_without_taking_owner_lock_from_queue(batch_queue, monkeypatch):
    env, entered, resume = batch_queue, Event(), Event()
    require_pair(env, monkeypatch)
    def storage(intents, **kwargs):
        entered.set()
        assert resume.wait(2)
        return tuple({'receipt': receipt(intent)} for intent in intents)
    env.storage.side_effect = storage
    item = env.make(1)
    calls = Calls().start(env.queue, env.owner, [item, env.make(2)])
    assert entered.wait(1)
    try:
        with env.owner._LOCK:
            assert env.queue.verify(env.owner)
            key = env.owner._key(item.execution)
            original = env.owner._REGISTRY.pop(key)
            assert not env.queue.verify(env.owner)
            env.owner._REGISTRY[key] = original
            assert env.queue.verify(env.owner)
    finally:
        resume.set()
        calls.join()


@pytest.mark.parametrize('fatal', [KeyboardInterrupt, SystemExit])
def test_fatal_after_group_selection_before_storage_cannot_strand_own_leader(batch_queue, monkeypatch, fatal):
    env, groups, lock = batch_queue, [], Lock()
    require_pair(env, monkeypatch)
    original = env.queue._choose
    def choose(*args, **kwargs):
        selected = original(*args, **kwargs)
        if selected:
            with lock:
                groups.append(tuple(request.intent.transition_id for request in selected))
            raise fatal('选中责任后本线程退出')
        return selected
    monkeypatch.setattr(env.queue, '_choose', choose)
    calls = Calls().start(env.queue, env.owner, [env.make(1), env.make(2)]).join()
    assert not calls.results and len(calls.errors) == 2
    for group in groups:
        errors = [calls.errors[key] for key in group]
        assert sum(isinstance(error, fatal) for error in errors) == 1
        assert all(isinstance(error, (fatal, OperationSettlementPending)) for error in errors)
    env.storage.assert_not_called()
    env.scalar.assert_not_called()


@pytest.mark.parametrize('fatal', [KeyboardInterrupt, SystemExit])
def test_fatal_during_enqueue_notification_removes_original_request(batch_queue, monkeypatch, fatal):
    env, notifications = batch_queue, []
    state = env.queue._state(env.owner)
    original = state.condition.notify_all
    def notify():
        original()
        notifications.append(True)
        if len(notifications) == 1:
            raise fatal('入队通知后退出')
    monkeypatch.setattr(state.condition, 'notify_all', notify)
    first = env.make(1)
    with pytest.raises(fatal):
        env.queue.submit(env.owner, first, deadline=monotonic() + 1)
    env.storage.assert_not_called()
    assert env.queue.runtime_counts(env.owner) == {'queued': 0, 'inflight': 0, 'leaders': 0}
    second = env.make(2)
    assert env.queue.submit(env.owner, second, deadline=monotonic() + 1) == receipt(second.intent)
    env.storage.assert_not_called()
    env.scalar.assert_called_once()
    assert env.scalar.call_args.args[0] is second.intent


@pytest.mark.parametrize('fatal', [KeyboardInterrupt, SystemExit])
def test_failure_capture_cannot_be_interrupted_by_hostile_sqlstate_property(fatal):
    from core.operations.terminal_submit_failure import _Failure
    class HostileError(RuntimeError):
        @property
        def sqlstate(self):
            raise fatal('不读取原异常属性')
    failure = _Failure.capture(HostileError('私有原文'))
    assert failure.kind == 'pending' and not failure.sqlstate
    first, second = failure.exception(), failure.exception()
    assert first is not second
    assert isinstance(first, OperationSettlementPending)
    assert '私有' not in str(first)
