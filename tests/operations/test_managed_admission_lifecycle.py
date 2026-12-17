"""批量准入未知结果作为独立责任参与状态、所有者重试及排空。"""
from threading import Event, Lock, enumerate as threads
from time import monotonic

import pytest

from core.operations import managed_admission_recovery as recovery
from core.operations import permit_lifecycle, permit_runtime, settlement
from core.runtime import assembly


@pytest.fixture
def release_state(monkeypatch):
    for key, value in (
        ("_RELEASE_LOCK", Lock()), ("_RELEASE_PENDING", {}), ("_RELEASE_INFLIGHT", 0),
        ("_ADMISSION_INFLIGHT", 0), ("_LEGACY_ADMISSIONS", set()), ("_PERMIT_RENEWALS", {}),
        ("_REGISTRATION_FAILED", Event()), ("_RELEASE_RETRY_THREAD", None),
    ):
        monkeypatch.setattr(permit_lifecycle, key, value)


def test_no_pending_keeps_status_and_stop_free_of_database_or_new_threads(release_state, monkeypatch):
    monkeypatch.setattr(recovery, "runtime_counts", lambda: {"pending": 0, "inflight": 0})
    monkeypatch.setattr(recovery, "resolve_pending", lambda **kwargs: pytest.fail("空队列不应取证"))
    previous = {thread.ident for thread in threads()}
    assert permit_lifecycle.idle_for_owner_retry()
    assert permit_lifecycle.stop_release_runtime(monotonic() + 1)
    assert {thread.ident for thread in threads()} == previous


@pytest.mark.parametrize("key", ["pending", "inflight"])
def test_pending_or_inflight_blocks_owner_retry_and_stop(release_state, monkeypatch, key):
    counts = {"pending": 0, "inflight": 0, key: 1}
    monkeypatch.setattr(recovery, "runtime_counts", lambda: counts)
    monkeypatch.setattr(recovery, "resolve_pending", lambda **kwargs: None)
    assert not permit_lifecycle.idle_for_owner_retry()
    assert not permit_lifecycle.stop_release_runtime(monotonic() + .01)
    assert permit_lifecycle.release_runtime_status()[f"batch_admission_{key}"] == 1


def test_stop_resolves_outside_release_lock_and_reuses_absolute_deadline(release_state, monkeypatch):
    counts = {"pending": 1, "inflight": 0}
    monkeypatch.setattr(recovery, "runtime_counts", lambda: counts)
    deadline = monotonic() + 1
    calls = []

    def resolve(*, deadline):
        assert permit_lifecycle._RELEASE_LOCK.acquire(blocking=False)
        permit_lifecycle._RELEASE_LOCK.release()
        calls.append(deadline)
        counts["pending"] = 0

    monkeypatch.setattr(recovery, "resolve_pending", resolve)
    assert permit_lifecycle.stop_release_runtime(deadline)
    assert calls == [deadline]
    assert permit_lifecycle.idle_for_owner_retry()


def test_resolving_batch_does_not_clear_preexisting_registration_failure(release_state, monkeypatch):
    permit_lifecycle.mark_admission_registration_failed()
    monkeypatch.setattr(recovery, "runtime_counts", lambda: {"pending": 0, "inflight": 0})
    assert not permit_lifecycle.stop_release_runtime(monotonic() + 1)
    assert permit_lifecycle.admission_registration_failed()


@pytest.mark.parametrize("draining", [False, True])
def test_runtime_counts_keep_pending_and_inflight_distinct(release_state, monkeypatch, draining):
    monkeypatch.setattr(recovery, "runtime_counts", lambda: {"pending": 3, "inflight": 1})
    monkeypatch.setattr(assembly, "_business_counts", lambda: {"accepted": 0, "active": 0})
    empty = dict.fromkeys(assembly.SETTLEMENT_COUNT_KEYS, 0)
    monkeypatch.setattr(settlement, "active_counts", lambda: empty)
    monkeypatch.setattr(settlement, "drain_counts", lambda: empty)
    counts = assembly._active_counts(draining=draining)
    assert counts["batch_admission_pending"] == 3
    assert counts["batch_admission_inflight"] == 1


def test_new_pending_published_after_first_idle_read_is_not_lost(release_state, monkeypatch):
    calls = iter(({"pending": 0, "inflight": 0}, {"pending": 1, "inflight": 0}))
    monkeypatch.setattr(recovery, "runtime_counts", lambda: next(calls))
    assert not permit_lifecycle.idle_for_owner_retry()
