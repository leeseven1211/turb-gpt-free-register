"""代理池 v2 的缺口估算。并发读取共用结果，容量预留仍由存储事务决定。"""
from __future__ import annotations

from dataclasses import dataclass, field
import threading
import time
from types import ModuleType

from core.storage.proxy import pool as store

NeedCache = dict[str, tuple[float, int]]


@dataclass
class _PendingRead:
    done: threading.Event = field(default_factory=threading.Event)
    invalidated: bool = False
    need: int = 0


def _estimate(key: str, policy: dict, pool: ModuleType) -> int:
    with pool._lock:
        profile = pool._profiles.get(key)
    if profile is None:
        return 0
    if not profile.waiting and time.monotonic() - profile.touched > policy["max_idle"]:
        return 0
    counts = store.availability(key, min_ttl=policy["min_ttl"])
    return policy["min_ready"] + int(profile.waiting) - sum(counts.values())


class InventoryReads:
    """短锁只保护缓存及各 profile 的在途读取，查库存与等待均在锁外。"""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self._pending: dict[str, _PendingRead] = {}

    def clear(self, cache: NeedCache) -> None:
        with self.lock:
            cache.clear()
            for read in self._pending.values():
                read.invalidated = True

    def need(self, key: str, policy: dict, pool: ModuleType, *, cache: NeedCache, ttl: float) -> int:
        while True:
            with self.lock:
                previous = cache.get(key)
                if previous is not None and time.monotonic() - previous[0] < ttl:
                    return previous[1]
                read = self._pending.get(key)
                if read is None:
                    read = self._pending[key] = _PendingRead()
                    break
            read.done.wait()
            if not read.invalidated:
                return read.need

        need = 0
        try:
            need = _estimate(key, policy, pool)
        except Exception:
            # 库存暂不可读时仍可消化已预留的候选，下一轮过期后再查询。
            need = 0
        finally:
            with self.lock:
                current = cache.get(key)
                if not read.invalidated and current is previous:
                    cache[key] = (time.monotonic(), need)
                read.need = current[1] if current is not None and current is not previous else need
                del self._pending[key]
                read.done.set()
        return need
