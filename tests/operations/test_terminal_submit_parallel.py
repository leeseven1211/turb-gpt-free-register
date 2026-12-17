"""默认八组独立I/O、actor隔离及本组故障边界。"""
from threading import Event, Lock, current_thread
from time import monotonic

import pytest

from core.operations.settlement_contracts import OperationSettlementPending
from tests.operations.terminal_submit_batch_support import batch_queue, Calls, receipt, require_pair, wait_until


class HeldGroups:
    def __init__(self, env, *, first_failure=None):
        self.env, self.first_failure = env, first_failure
        self.lock, self.groups, self.owners = Lock(), [], []
        self.entered, self.release = [Event() for _ in range(10)], [Event() for _ in range(10)]
        self.active = self.peak = 0

    def __call__(self, intents, **kwargs):
        state = self.env.queue._state(self.env.owner)
        with state.condition:
            live = [group for lane in state.lanes.values() for group in lane.active_groups.values()
                    if tuple(request.intent for request in group) == intents]
            assert len(live) == 1 and live[0].owner in live[0].members
            owner_id = live[0].owner.intent.transition_id
        with self.lock:
            ordinal = len(self.groups)
            self.groups.append(intents)
            self.owners.append((owner_id, current_thread().ident))
            self.active += 1
            self.peak = max(self.peak, self.active)
        self.entered[ordinal].set()
        try:
            assert self.release[ordinal].wait(3)
            if ordinal == 0 and self.first_failure is not None:
                raise self.first_failure
            return tuple({'receipt': receipt(intent)} for intent in intents)
        finally:
            with self.lock:
                self.active -= 1

    def finish(self):
        for release in self.release:
            release.set()


def run_pair(env, calls, first):
    items = [env.make(first), env.make(first + 1)]
    calls.start(env.queue, env.owner, items, deadlines=[monotonic() + 5] * 2)
    return items


@pytest.mark.parametrize('failure', ['slow', 'unknown_commit', 'fatal'])
def test_two_groups_overlap_and_first_cannot_delay_second_ack(batch_queue, monkeypatch, failure):
    env, calls = batch_queue, Calls()
    require_pair(env, monkeypatch, every_group=True)
    error = None
    if failure == 'unknown_commit':
        error = RuntimeError('私有提交错误')
        error.commit_uncertain = True
    elif failure == 'fatal':
        error = KeyboardInterrupt('私有控制错误')
    held = HeldGroups(env, first_failure=error)
    env.storage.side_effect = held
    items = run_pair(env, calls, 1)
    assert held.entered[0].wait(1)
    items += run_pair(env, calls, 3)
    try:
        assert held.entered[1].wait(1) and held.peak == 2
        with env.owner._LOCK:
            assert env.queue.verify(env.owner)
        held.release[1].set()
        wait_until(lambda: {'transition-3', 'transition-4'} <= calls.results.keys())
        assert not {'transition-1', 'transition-2'} & (calls.results.keys() | calls.errors.keys())
        assert env.queue.runtime_counts(env.owner)['inflight'] == 2
    finally:
        held.finish()
        calls.join()
    threads = {item.intent.transition_id: thread.ident for item, thread in zip(items, calls.threads)}
    assert all(threads[owner] == thread for owner, thread in held.owners)
    if failure == 'slow':
        assert not calls.errors and len(calls.results) == 4
    else:
        errors = [calls.errors['transition-1'], calls.errors['transition-2']]
        assert len(calls.results) == 2 and len({id(error) for error in errors}) == 2
        assert sum(isinstance(error, KeyboardInterrupt) for error in errors) == int(failure == 'fatal')
        assert all(isinstance(error, (KeyboardInterrupt, OperationSettlementPending)) for error in errors)
    env.scalar.assert_not_called()


def test_default_eight_groups_fill_and_ninth_refills_after_real_completion(batch_queue, monkeypatch):
    env, calls = batch_queue, Calls()
    assert env.queue._MAX_ACTIVE_GROUPS == 8
    require_pair(env, monkeypatch, every_group=True)
    held = HeldGroups(env)
    env.storage.side_effect = held
    try:
        for index in range(8):
            run_pair(env, calls, index * 2 + 1)
            assert held.entered[index].wait(1)
        assert held.active == held.peak == 8
        run_pair(env, calls, 17)
        wait_until(lambda: env.queue.runtime_counts(env.owner)['queued'] == 2)
        assert not held.entered[8].is_set()
        with env.owner._LOCK:
            assert env.queue.verify(env.owner)
        held.release[3].set()
        assert held.entered[8].wait(1)
        assert held.active == 8 and held.peak == 8
        assert len(held.groups) == 9 and all(len(group) == 2 for group in held.groups)
    finally:
        held.finish()
        calls.join()
    assert not calls.errors and len(calls.results) == 18
    env.scalar.assert_not_called()


def test_conflicting_head_yields_to_independent_group_without_scalar(batch_queue, monkeypatch):
    env, calls = batch_queue, Calls()
    require_pair(env, monkeypatch, every_group=True)
    held = HeldGroups(env)
    env.storage.side_effect = held
    run_pair(env, calls, 1)
    assert held.entered[0].wait(1)
    calls.start(env.queue, env.owner, [env.make(3, account=1001)])
    wait_until(lambda: env.queue.runtime_counts(env.owner)['queued'] == 1)
    run_pair(env, calls, 4)
    try:
        assert held.entered[1].wait(1)
        assert {intent.origin['run_id'] for intent in held.groups[1]} == {4, 5}
        assert 'transition-3' not in calls.results and 'transition-3' not in calls.errors
        env.scalar.assert_not_called()
        held.release[1].set()
        wait_until(lambda: {'transition-4', 'transition-5'} <= calls.results.keys())
        assert env.queue.runtime_counts(env.owner)['queued'] == 1
        calls.start(env.queue, env.owner, [env.make(6)])
        held.release[0].set()
        assert held.entered[2].wait(1)
        assert {intent.origin['run_id'] for intent in held.groups[2]} == {3, 6}
    finally:
        held.finish()
        calls.join()
    assert not calls.errors and len(calls.results) == 6
    env.scalar.assert_not_called()


def test_stop_blocks_new_groups_but_selected_groups_wait_for_their_io(batch_queue, monkeypatch):
    env, calls = batch_queue, Calls()
    require_pair(env, monkeypatch, every_group=True)
    held = HeldGroups(env)
    env.storage.side_effect = held
    run_pair(env, calls, 1)
    assert held.entered[0].wait(1)
    run_pair(env, calls, 3)
    assert held.entered[1].wait(1)
    with env.owner._LOCK:
        env.owner._STOP = True
    run_pair(env, calls, 5)
    try:
        wait_until(lambda: {'transition-5', 'transition-6'} <= calls.errors.keys())
        assert len(held.groups) == 2 and not calls.results
        assert env.queue.runtime_counts(env.owner)['inflight'] == 4
        held.release[1].set()
        wait_until(lambda: {'transition-3', 'transition-4'} <= calls.results.keys())
        assert 'transition-1' not in calls.results and 'transition-2' not in calls.results
    finally:
        held.finish()
        calls.join()
    assert len(calls.results) == 4 and len(calls.errors) == 2


@pytest.mark.parametrize('window', ['selected', 'before_publish'])
def test_fatal_gap_cleans_only_own_group_while_another_stays_live(batch_queue, monkeypatch, window):
    env, calls = batch_queue, Calls()
    require_pair(env, monkeypatch, every_group=True)
    held = HeldGroups(env)
    env.storage.side_effect = held
    run_pair(env, calls, 1)
    assert held.entered[0].wait(1)
    original_choose, original_publish = env.queue._choose, env.queue._publish
    if window == 'selected':
        def choose(*args, **kwargs):
            group = original_choose(*args, **kwargs)
            if group and any(request.intent.origin['run_id'] == 3 for request in group):
                raise KeyboardInterrupt('新组选中后退出')
            return group
        monkeypatch.setattr(env.queue, '_choose', choose)
    else:
        interrupted = []
        def publish(state, key, lane, group, **kwargs):
            if not interrupted and any(request.intent.origin['run_id'] == 3 for request in group):
                interrupted.append(True)
                raise KeyboardInterrupt('新组I/O后发布前退出')
            return original_publish(state, key, lane, group, **kwargs)
        monkeypatch.setattr(env.queue, '_publish', publish)
    run_pair(env, calls, 3)
    try:
        if window == 'before_publish':
            assert held.entered[1].wait(1)
            held.release[1].set()
        wait_until(lambda: {'transition-3', 'transition-4'} <= calls.errors.keys())
        assert not calls.results
        assert env.queue.runtime_counts(env.owner)['inflight'] == 2
        with env.owner._LOCK:
            assert env.queue.verify(env.owner)
    finally:
        held.finish()
        calls.join()
    assert {'transition-1', 'transition-2'} <= calls.results.keys()
    env.scalar.assert_not_called()
