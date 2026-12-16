"""代理池库存缺口读取；只替换库存查询，不接触供应商。"""
from concurrent.futures import ThreadPoolExecutor
import threading
from unittest.mock import Mock

import pytest

from core.proxy import pool, pool_v2


@pytest.fixture(autouse=True)
def isolated_inventory(monkeypatch):
    monkeypatch.setattr(pool_v2, "_NEED_CACHE", {})
    monkeypatch.setattr(pool_v2, "_STATES", {})
    monkeypatch.setattr(pool_v2, "_policy", lambda: {"min_ready": 2, "max_idle": 300, "min_ttl": 30})
    monkeypatch.setattr(pool, "_profiles", {})


def _state(key: str, *, queued: bool = True):
    state = pool_v2.ProducerState(key, "711proxy", {}, key)
    if queued:
        state.queue.put(({"resource_id": key}, object()))
    pool._profiles[key] = pool.Profile(key, state.provider, {}, waiting=3)
    pool_v2._STATES[key] = state
    return state


def _need(state):
    return pool_v2._need_for_state(state, pool_v2._policy())


@pytest.mark.parametrize("fails, expected", [(False, 2), (True, 0)])
def test_concurrent_cache_miss_shares_one_read_then_refreshes(monkeypatch, fails, expected):
    state = _state("IN")
    entered, release, all_started = (threading.Event() for _ in range(3))
    readers = set()
    clock = [100.0]
    calls = []

    class ObservedCache(dict):
        def get(self, key):
            # 此处持有缓存锁，确认所有调用方均已进入缺口查询后才放行慢读。
            readers.add(threading.get_ident())
            if len(readers) == 8:
                all_started.set()
            return super().get(key)

    def availability(key, *, min_ttl):
        calls.append((key, min_ttl))
        if len(calls) == 1:
            entered.set()
            if not release.wait(5) or fails:
                raise RuntimeError("库存读取失败")
            return {"ready": 2, "fetching": 1}
        return {"ready": 4, "fetching": 0}

    monkeypatch.setattr(pool_v2, "_NEED_CACHE", ObservedCache())
    monkeypatch.setattr(pool_v2.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(pool_v2.store, "availability", availability)
    with ThreadPoolExecutor(max_workers=8) as executor:
        try:
            owner = executor.submit(_need, state)
            assert entered.wait(2)
            clock[0] += 1
            others = [executor.submit(_need, state) for _ in range(7)]
            assert all_started.wait(2)
            assert not any(future.done() for future in others)
        finally:
            release.set()
        assert [future.result(timeout=3) for future in [owner, *others]] == [expected] * 8

    assert _need(state) == expected
    assert calls == [("IN", 30)]
    clock[0] += 1
    assert _need(state) == 1
    assert calls == [("IN", 30), ("IN", 30)]


def test_unrelated_profiles_can_read_in_parallel(monkeypatch):
    first, second = _state("IN"), _state("JP")
    together = threading.Barrier(2)

    def availability(key, *, min_ttl):
        together.wait(timeout=3)
        return {"ready": 1 if key == "IN" else 2, "fetching": 0}

    monkeypatch.setattr(pool_v2.store, "availability", availability)
    with ThreadPoolExecutor(max_workers=2) as executor:
        assert list(executor.map(_need, [first, second])) == [4, 3]


@pytest.mark.parametrize("reset", [False, True])
def test_slow_read_never_replaces_more_recent_inventory(monkeypatch, reset):
    state = _state("IN")
    entered, release = threading.Event(), threading.Event()
    calls = []

    def availability(key, *, min_ttl):
        calls.append(key)
        if len(calls) == 1:
            entered.set()
            if not release.wait(5):
                raise RuntimeError("等待超时")
            return {"ready": 1, "fetching": 0}
        return {"ready": 4, "fetching": 0}

    monkeypatch.setattr(pool_v2.store, "availability", availability)
    monkeypatch.setattr(pool_v2.time, "monotonic", lambda: 100.0)
    with ThreadPoolExecutor(max_workers=2) as executor:
        try:
            owner = executor.submit(_need, state)
            assert entered.wait(2)
            if reset:
                pool_v2._clear_need_cache()
            else:
                with pool_v2._NEED_CACHE_LOCK:
                    pool_v2._NEED_CACHE[state.key] = (100.0, 1)
            next_read = executor.submit(_need, state)
        finally:
            release.set()
        assert owner.result(timeout=3) == 4
        assert next_read.result(timeout=3) == 1
    assert _need(state) == 1
    assert calls == (["IN", "IN"] if reset else ["IN"])


def test_worker_skips_empty_queues_but_snapshot_reports_their_demand(monkeypatch):
    _state("IN", queued=False)
    availability = Mock(return_value={"ready": 2, "fetching": 1})
    monkeypatch.setattr(pool_v2.store, "availability", availability)
    policy = Mock(wraps=pool_v2._policy)
    monkeypatch.setattr(pool_v2, "_policy", policy)

    assert pool_v2._pick_state() is None
    policy.assert_not_called()
    availability.assert_not_called()
    queued = _state("JP")
    assert pool_v2._pick_state() is queued
    availability.assert_called_once_with("JP", min_ttl=30)
    needs = {entry["key"]: entry["need"] for entry in pool_v2.snapshot()["states"]}
    assert needs == {"IN": 2, "JP": 2}
