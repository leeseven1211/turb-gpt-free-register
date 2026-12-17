"""有界结算工作池的并行、唯一责任和真实停机回归，不访问数据库。"""
from concurrent.futures import Future
from threading import Event, Thread
from time import monotonic, sleep

import pytest

from core.operations import settlement, settlement_workers as workers
from core.runtime.context import AdmissionGate
from tests.operations.settlement_coordinator_support import execution, registry


def ready_item(index):
    job = execution(str(index))
    item = settlement.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    item.callback_exited = True
    item._receipt = {"transition_id": "test"}
    return item


def wait_until(predicate, seconds=1):
    end = monotonic() + seconds
    while not predicate() and monotonic() < end:
        sleep(.002)
    assert predicate()


def test_eight_distinct_items_overlap_but_each_original_is_scheduled_once(registry, monkeypatch):
    entered = [Event() for _ in range(9)]
    resume = Event()
    items = [ready_item(index) for index in range(9)]
    calls = []

    def progress(item):
        calls.append(item)
        entered[items.index(item)].set()
        assert resume.wait(2)

    monkeypatch.setattr(settlement, "_progress", progress)
    with settlement._LOCK:
        assert workers.start(settlement)
    try:
        for item in items[:8]:
            assert workers.schedule(settlement, item)
        assert not workers.schedule(settlement, items[0])
        assert not workers.schedule(settlement, items[8])
        assert all(event.wait(1) for event in entered[:8])
        assert len(calls) == 8
        assert settlement.active_counts()["compensation_inflight"] == 8
        assert not settlement._local_work_idle()
    finally:
        resume.set()
        wait_until(lambda: not settlement._CLEANUP_FUTURES)
        assert workers.stop(settlement, monotonic() + 1)
    assert all(calls.count(item) == 1 for item in items[:8])


def test_slow_account_does_not_prevent_independent_account_finishing(registry, monkeypatch):
    entered, resume, other = Event(), Event(), Event()
    first, second = ready_item(1), ready_item(2)

    def progress(item):
        if item is first:
            entered.set()
            assert resume.wait(2)
        else:
            other.set()

    monkeypatch.setattr(settlement, "_progress", progress)
    workers.start(settlement)
    try:
        assert workers.schedule(settlement, first)
        assert entered.wait(1)
        assert workers.schedule(settlement, second)
        assert other.wait(.2)
        assert not first.released
    finally:
        resume.set()
        wait_until(lambda: not settlement._CLEANUP_FUTURES)
        assert workers.stop(settlement, monotonic() + 1)


def test_stop_timeout_retains_pool_and_future_until_real_worker_exit(registry, monkeypatch):
    entered, resume = Event(), Event()
    item = ready_item(1)

    def progress(item):
        entered.set()
        assert resume.wait(2)

    monkeypatch.setattr(settlement, "_progress", progress)
    assert settlement.start_runtime()
    assert entered.wait(1)
    original_pool = settlement._CLEANUP_POOL
    start = monotonic()
    try:
        assert not settlement.stop_runtime(start + .02)
        assert monotonic() - start < .15
        assert settlement._CLEANUP_POOL is original_pool
        assert item in settlement._CLEANUP_FUTURES
        assert not settlement._local_work_idle()
        assert not settlement.start_runtime()
        assert settlement._STOP
    finally:
        resume.set()
        wait_until(lambda: not settlement._CLEANUP_FUTURES)
        # 本替身没有真实许可归还，保留原责任；只检验线程被准确 join。
        assert workers.stop(settlement, monotonic() + 1)
    assert settlement._CLEANUP_POOL is None


def test_worker_exception_closes_claims_and_future_is_not_silently_lost(registry, monkeypatch):
    item = ready_item(1)

    def fail(item):
        raise RuntimeError("模拟工作线程失败")

    monkeypatch.setattr(settlement, "_progress", fail)
    workers.start(settlement)
    try:
        assert workers.schedule(settlement, item)
        wait_until(lambda: settlement._CARRIER_ERROR == "settlement_worker_failed")
        assert not settlement._claim_healthy()
        assert item in settlement._REGISTRY.values()
        assert not item.released
    finally:
        wait_until(lambda: not settlement._CLEANUP_FUTURES)
        assert workers.stop(settlement, monotonic() + 1)


def test_queued_future_counts_as_owned_even_before_progress_enters(registry):
    item = ready_item(1)
    future = Future()
    settlement._CLEANUP_FUTURES[item] = future
    assert settlement.active_counts()["compensation_inflight"] == 1
    assert not settlement._local_work_idle()
    settlement._CLEANUP_FUTURES.clear()


def test_stopped_pool_does_not_reopen_stop_state(registry):
    workers.start(settlement)
    settlement._STOP = settlement._CLEANUP_STOPPING = True
    assert not settlement.start_runtime()
    assert settlement._STOP
    assert workers.stop(settlement, monotonic() + 1)


def test_owner_loss_blocks_claims_but_preserves_exact_owned_compensation(registry, monkeypatch):
    gate = AdmissionGate()
    gate.unblock("startup")
    gate.block("owner_lost")
    monkeypatch.setattr(settlement, "_ADMISSION", gate)
    finished = Event()
    item = ready_item(1)
    monkeypatch.setattr(settlement, "_progress", lambda item: finished.set())
    workers.start(settlement)
    try:
        assert not settlement._claim_healthy()
        assert workers.schedule(settlement, item)
        assert finished.wait(.5)
        assert "owner_lost" in gate.reasons()
    finally:
        wait_until(lambda: not settlement._CLEANUP_FUTURES)
        assert workers.stop(settlement, monotonic() + 1)


def test_unexpected_future_cancellation_is_a_visible_carrier_failure(registry):
    item = ready_item(1)
    future = Future()
    settlement._CLEANUP_FUTURES[item] = future
    assert future.cancel()
    workers._completed(settlement, item, future)
    assert settlement._CARRIER_ERROR == "settlement_worker_cancelled"
    assert not settlement._claim_healthy()
    assert not item.released


def test_real_carrier_runs_two_original_cleanup_callbacks_concurrently(registry, monkeypatch):
    items = [ready_item(index) for index in (1, 2)]
    entered, resume = [Event(), Event()], Event()

    def progress(item):
        entered[items.index(item)].set()
        assert resume.wait(2)
        with settlement._CONDITION:
            item.released = item.execution.released = True
            settlement._EXPECTED.discard(settlement._key(item.execution, item.ticket))
            settlement._CONDITION.notify_all()

    monkeypatch.setattr(settlement, "_progress", progress)
    assert settlement.start_runtime()
    try:
        assert all(event.wait(.5) for event in entered)
        assert len(settlement._CLEANUP_FUTURES) == 2
    finally:
        resume.set()
        assert settlement.drain_runtime(monotonic() + 1)
        assert settlement.stop_runtime(monotonic() + 1)
    assert not settlement._CLEANUP_FUTURES
    assert settlement._CLEANUP_POOL is None


def test_stopped_managed_entry_defers_but_direct_exact_compensation_keeps_original_semantics(registry, monkeypatch):
    item = ready_item(1)
    item.release_requested = True
    settlement._STOP = True
    released = []

    def release(execution, reason, deadline):
        released.append(execution)
        execution.released = True

    monkeypatch.setattr(settlement, "_release_execution", release)
    token = workers._MANAGED_PROGRESS.set(True)
    try:
        settlement._progress(item)
    finally:
        workers._MANAGED_PROGRESS.reset(token)
    assert released == [] and not item.released
    settlement._progress(item)
    assert released == [item.execution] and item.released
