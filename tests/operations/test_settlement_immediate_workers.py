"""协调线程未轮询时，原责任仍能有界补槽；不访问数据库。"""
from concurrent.futures import Future
from threading import Event, Lock
from time import monotonic, sleep

from core.operations import settlement, settlement_workers as workers
from tests.operations.settlement_coordinator_support import execution, registry


def original(index, *, exited=True):
    job = execution(str(index))
    item = settlement.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    item.callback_exited, item.callback_active = exited, not exited
    item._receipt = {"transition_id": "test"}
    return item


def wait_until(predicate):
    deadline = monotonic() + 1
    while not predicate() and monotonic() < deadline:
        sleep(.002)
    assert predicate()


def close_pool():
    wait_until(lambda: not settlement._CLEANUP_FUTURES)
    assert workers.stop(settlement, monotonic() + 1)


def test_callback_exit_schedules_exact_item_without_carrier_poll(registry, monkeypatch):
    item, entered = original(1, exited=False), Event()
    monkeypatch.setattr(settlement, "_progress", lambda found: entered.set() if found is item else None)
    workers.start(settlement)
    try:
        settlement.callback_exited(item.execution)
        assert entered.wait(.5)
        assert settlement._THREAD is None
    finally:
        close_pool()


def test_release_request_schedules_without_carrier_poll(registry, monkeypatch):
    item, entered = original(1), Event()
    monkeypatch.setattr(settlement, "_progress", lambda found: entered.set() if found is item else None)
    workers.start(settlement)
    try:
        settlement.request_release(item.execution, reason="测试归还")
        assert entered.wait(.5)
        assert item.release_requested and item.reason == "测试归还"
    finally:
        close_pool()


def test_freed_slot_immediately_starts_waiting_ninth_item(registry, monkeypatch):
    items = [original(index) for index in range(9)]
    entered, resume = [Event() for _ in items], [Event() for _ in items]
    lock, active, peak = Lock(), 0, 0

    def progress(item):
        nonlocal active, peak
        index = items.index(item)
        with lock:
            active += 1
            peak = max(peak, active)
        entered[index].set()
        assert resume[index].wait(2)
        with lock:
            active -= 1

    monkeypatch.setattr(settlement, "_progress", progress)
    workers.start(settlement)
    try:
        for item in items[:8]:
            assert workers.schedule(settlement, item)
        assert all(event.wait(.5) for event in entered[:8])
        assert not workers.schedule(settlement, items[8])
        resume[0].set()
        assert entered[8].wait(.5)
        assert peak == 8
        assert settlement._THREAD is None
    finally:
        for event in resume:
            event.set()
        close_pool()


def test_release_during_inflight_is_retained_for_one_followup(registry, monkeypatch):
    item, entered, resume, followed = original(1), Event(), Event(), Event()
    calls = []

    def progress(found):
        calls.append(found)
        if len(calls) == 1:
            with settlement._LOCK:
                item.inflight = True
            entered.set()
            assert resume.wait(2)
            with settlement._LOCK:
                item.inflight = False
        else:
            followed.set()

    monkeypatch.setattr(settlement, "_progress", progress)
    workers.start(settlement)
    try:
        assert workers.schedule(settlement, item)
        assert entered.wait(.5)
        settlement.request_release(item.execution)
        resume.set()
        assert followed.wait(.5)
        wait_until(lambda: not settlement._CLEANUP_FUTURES)
        assert calls == [item, item]
    finally:
        resume.set()
        close_pool()


def test_synchronous_done_callback_does_not_recurse_or_spin(registry, monkeypatch):
    items = [original(index) for index in range(40)]
    submitted = []

    class ImmediatePool:
        def submit(self, method, owner, item):
            submitted.append(item)
            result = Future()
            result.set_result(None)
            return result

    monkeypatch.setattr(settlement, "_CLEANUP_POOL", ImmediatePool())
    for item in items:
        item._worker_requested = True
    assert workers.schedule(settlement, items[0])
    assert submitted == items
    assert not settlement._CLEANUP_FUTURES
    assert not any(item._worker_requested for item in items)
    assert not settlement._CARRIER_ERROR
    settlement._CLEANUP_POOL = None


def test_stopping_or_failed_completion_does_not_refill(registry, monkeypatch):
    first, waiting = original(1), original(2)
    waiting._worker_requested = True
    future = Future()
    settlement._CLEANUP_FUTURES[first] = future
    future.set_result(None)
    monkeypatch.setattr(settlement, "_STOP", True)
    workers._completed(settlement, first, future)
    assert waiting._worker_requested
    assert not settlement._CLEANUP_FUTURES
    monkeypatch.setattr(settlement, "_STOP", False)
    expected, foreign = Future(), Future()
    settlement._CLEANUP_FUTURES[first] = expected
    foreign.set_result(None)
    workers._completed(settlement, first, foreign)
    assert settlement._CARRIER_ERROR == "settlement_worker_identity_conflict"
    assert settlement._CLEANUP_FUTURES[first] is expected
    settlement._CLEANUP_FUTURES.clear()
