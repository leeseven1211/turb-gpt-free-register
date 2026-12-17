"""原生单项与明确回退共用有界终态槽，原调用者同步持有真实I/O。"""
from collections import Counter
from threading import Event, Lock, current_thread
from time import monotonic

import pytest

from core.operations.settlement_contracts import OperationSettlementPending
from tests.operations.terminal_submit_batch_support import batch_queue, Calls, receipt, require_pair, wait_until


class HoldIO:
    def __init__(self, env):
        self.env, self.lock = env, Lock()
        self.entered, self.release = [Event() for _ in range(40)], [Event() for _ in range(40)]
        self.batch_release = [Event() for _ in range(40)]
        self.calls, self.active, self.peak = [], 0, 0

    def enter(self, kind, intents, deadline):
        with self.env.owner._LOCK:
            assert self.env.queue.verify(self.env.owner)
        state = self.env.queue._state(self.env.owner)
        with state.condition:
            groups = [group for lane in state.lanes.values() for group in lane.active_groups.values()
                      if tuple(request.intent for request in group) == tuple(intents)]
            assert len(groups) == 1 and groups[0].owner in groups[0].members
            group = groups[0]
            if kind == 'scalar':
                assert len(group) == 1 and group.owner.intent is intents[0]
            scalar_only = getattr(group.owner, 'scalar_only', False)
        first = min(intent.origin['run_id'] for intent in intents)
        with self.lock:
            self.calls.append((kind, tuple(intents), deadline, current_thread().ident, scalar_only))
            self.active += 1
            self.peak = max(self.peak, self.active)
        self.entered[first].set()
        try:
            events = self.batch_release if kind == 'batch' else self.release
            assert events[first].wait(3)
        finally:
            with self.lock:
                self.active -= 1

    def scalar(self, intent, **kwargs):
        self.enter('scalar', (intent,), kwargs['deadline'])
        return receipt(intent)

    def finish(self):
        for release in [*self.release, *self.batch_release]:
            release.set()


def test_eight_singletons_hold_slots_and_ninth_waits_for_real_scalar_completion(batch_queue):
    env, calls = batch_queue, Calls()
    assert env.queue._MAX_ACTIVE_GROUPS == 8
    held = HoldIO(env)
    env.scalar.side_effect = held.scalar
    try:
        for index in range(1, 9):
            calls.start(env.queue, env.owner, [env.make(index)])
            assert held.entered[index].wait(1)
        assert held.active == held.peak == 8
        calls.start(env.queue, env.owner, [env.make(9)])
        wait_until(lambda: env.queue.runtime_counts(env.owner)['queued'] == 1)
        assert not held.entered[9].is_set()
        held.release[1].set()
        assert held.entered[9].wait(1)
        assert held.active == held.peak == 8
    finally:
        held.finish()
        calls.join()
    assert not calls.errors and len(calls.results) == 9
    assert len(held.calls) == 9 and all(not row[4] for row in held.calls)
    env.storage.assert_not_called()


def test_batch_groups_and_singletons_share_the_same_default_eight_slots(batch_queue, monkeypatch):
    env, calls = batch_queue, Calls()
    original_choose = env.queue._choose
    require_pair(env, monkeypatch, every_group=True)
    held = HoldIO(env)
    def batch(intents, **kwargs):
        held.enter('batch', intents, kwargs['deadline'])
        return tuple({'receipt': receipt(intent)} for intent in intents)
    env.storage.side_effect, env.scalar.side_effect = batch, held.scalar
    try:
        for first in (1, 3):
            calls.start(env.queue, env.owner, [env.make(first), env.make(first + 1)])
            assert held.entered[first].wait(1)
        monkeypatch.setattr(env.queue, '_choose', original_choose)
        for index in range(5, 11):
            calls.start(env.queue, env.owner, [env.make(index)])
            assert held.entered[index].wait(1)
        assert held.active == held.peak == 8
        calls.start(env.queue, env.owner, [env.make(11)])
        wait_until(lambda: env.queue.runtime_counts(env.owner)['queued'] == 1)
        assert not held.entered[11].is_set()
        held.batch_release[1].set()
        assert held.entered[11].wait(1) and held.peak == 8
    finally:
        held.finish()
        calls.join()
    assert not calls.errors and len(calls.results) == 11
    assert Counter(row[0] for row in held.calls) == {'batch': 2, 'scalar': 7}


def test_sixteen_explicit_fallbacks_reacquire_slots_without_rebatch_or_caller_change(batch_queue, monkeypatch):
    env, calls, items, deadlines = batch_queue, Calls(), [], {}
    require_pair(env, monkeypatch, every_group=True)
    held = HoldIO(env)
    def batch(intents, **kwargs):
        held.enter('batch', intents, kwargs['deadline'])
        return tuple({'fallback': True} for _ in intents)
    env.storage.side_effect, env.scalar.side_effect = batch, held.scalar
    try:
        for first in range(1, 17, 2):
            pair = [env.make(first), env.make(first + 1)]
            deadline = monotonic() + 5
            deadlines.update({item.intent.transition_id: deadline for item in pair})
            items.extend(pair)
            calls.start(env.queue, env.owner, pair, deadlines=[deadline, deadline])
            assert held.entered[first].wait(1)
        assert held.active == 8
        for first in range(1, 17, 2):
            held.batch_release[first].set()
        wait_until(lambda: len([row for row in held.calls if row[0] == 'scalar']) == 8)
        wait_until(lambda: env.queue.runtime_counts(env.owner)['queued'] == 8)
        assert held.active == held.peak == 8 and env.storage.call_count == 8
        with env.owner._LOCK:
            assert env.queue.verify(env.owner)
    finally:
        held.finish()
        calls.join()
    assert not calls.errors and len(calls.results) == 16
    scalar_rows = [row for row in held.calls if row[0] == 'scalar']
    assert len(scalar_rows) == 16 and env.storage.call_count == 8
    by_transition = {item.intent.transition_id: (item, thread.ident) for item, thread in zip(items, calls.threads)}
    for _, (intent,), deadline, thread, scalar_only in scalar_rows:
        item, caller = by_transition[intent.transition_id]
        assert intent is item.intent and deadline == deadlines[intent.transition_id]
        assert thread == caller and scalar_only and item.inflight


@pytest.mark.parametrize('boundary', ['stop', 'deadline'])
def test_explicit_fallback_does_not_restart_after_stop_or_new_shutdown_deadline(batch_queue, monkeypatch, boundary):
    env, calls = batch_queue, Calls()
    require_pair(env, monkeypatch)
    def batch(intents, **kwargs):
        with env.owner._LOCK:
            if boundary == 'stop':
                env.owner._STOP = True
            else:
                env.owner._DEADLINE = monotonic() - .001
        return tuple({'fallback': True} if intent.origin['run_id'] == 1 else {'receipt': receipt(intent)}
                     for intent in intents)
    env.storage.side_effect = batch
    items = [env.make(1), env.make(2)]
    identities = [(item.intent, item._submit) for item in items]
    calls.start(env.queue, env.owner, items).join()
    assert calls.results.keys() == {'transition-2'}
    assert isinstance(calls.errors['transition-1'], OperationSettlementPending)
    assert all(item.intent is intent and item._submit is submit and item.inflight
               for item, (intent, submit) in zip(items, identities))
    env.storage.assert_called_once()
    env.scalar.assert_not_called()


@pytest.mark.parametrize('fatal', [False, True])
def test_active_scalar_retains_slot_until_real_io_exit_even_after_stop(batch_queue, fatal):
    env, calls, entered, resume = batch_queue, Calls(), Event(), Event()
    def scalar(intent, **kwargs):
        entered.set()
        assert resume.wait(2)
        if fatal:
            raise KeyboardInterrupt('原scalar退出')
        return receipt(intent)
    env.scalar.side_effect = scalar
    calls.start(env.queue, env.owner, [env.make(1)])
    assert entered.wait(1)
    with env.owner._LOCK:
        env.owner._STOP = True
    calls.start(env.queue, env.owner, [env.make(2)])
    try:
        wait_until(lambda: 'transition-2' in calls.errors)
        assert 'transition-1' not in calls.results and 'transition-1' not in calls.errors
        assert env.queue.runtime_counts(env.owner)['inflight'] == 1
        with env.owner._LOCK:
            assert env.queue.verify(env.owner)
    finally:
        resume.set()
        calls.join()
    if fatal:
        assert isinstance(calls.errors['transition-1'], KeyboardInterrupt)
    else:
        assert 'transition-1' in calls.results
    env.storage.assert_not_called()
