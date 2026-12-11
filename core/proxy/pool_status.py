"""代理池的库存快照和本地线程状态。"""
from __future__ import annotations

import time


def snapshot() -> dict:
    from core.proxy import pool

    policy = pool.settings()
    configured_keys = {pool._profile_key(provider, options) for provider, options in pool._configured_profile_options()}
    with pool._lock:
        waiting = sum(profile.waiting for profile in pool._profiles.values())
        workers = 0
        country_profiles = []
        for profile in pool._profiles.values():
            if profile.provider != "proxy_pool" and not pool.is_supply_source(profile.provider):
                continue
            region = str(profile.options.get("region") or "").strip().upper()
            if not region:
                continue
            counts = dict(pool.store.counts(profile.key))
            active = sum(counts.get(state, 0) for state in ("fetching", "ready", "leased", "shared"))
            configured = profile.key in configured_keys
            # 配置移除后保留仍有等待或活跃库存的历史 profile；仅有空闲索引的 profile 不再展示。
            if configured or profile.waiting > 0 or active > 0:
                country_profiles.append((profile, region, counts, configured))
        country_profiles.sort(key=lambda item: (item[1], not item[3], item[0].provider, item[0].key))
    country_pools = []
    for profile, region, counts, configured in country_profiles:
        country_pools.append({
            "provider": profile.provider,
            "region": region,
            "counts": counts,
            "waiting_local": profile.waiting,
            "target_ready": min(policy["max_size"], profile.waiting + (policy["min_ready"] if configured else 0)),
            "configured": configured,
            "last_supply_error": profile.last_supply_error,
            "last_supply_error_class": profile.last_supply_error_class,
            "retry_after_seconds": max(0, int(profile.retry_after - time.monotonic() + 0.999)),
        })
    required = len(configured_keys) * policy["min_ready"]
    warning = (
        f"每国最小可用库存 {policy['min_ready']} 超过每国最大容量 {policy['max_size']}"
        if policy["min_ready"] > policy["max_size"] else None
    )
    result = {"policy": policy, "counts": pool.store.counts(), "waiting_local": waiting,
              "workers_local": workers, "items": pool.store.public_items(), "country_pools": country_pools,
              "min_ready_total": required, "capacity_warning": warning,
              "worker_budget_local": {"supply": (policy["workers"] + 1) // 2,
                                      "check": policy["workers"] // 2,
                                      "alternating": policy["workers"] == 1}}
    try:
        from core.proxy import pool_v2

        if pool_v2.running():
            result["v2"] = pool_v2.snapshot()
    except Exception:
        pool.logger.debug("读取代理池 v2 快照失败", exc_info=True)
    return result


def worker_status() -> dict:
    """只读取 v2 的本地线程状态，无需查询库存或供应商配置。"""
    from core.proxy import pool

    try:
        from core.proxy import pool_v2

        with pool_v2._LOCK:
            workers_alive = sum(thread.is_alive() for thread in pool_v2._threads())
    except Exception:
        workers_alive = 0
    alive = bool(workers_alive)
    stopping = pool._stop.is_set()
    return {"started": alive, "alive": alive, "workers_alive": workers_alive,
            "running": alive and not stopping, "idle": False, "stopping": stopping,
            "state": "stopping" if stopping else "running" if alive else "stopped"}
