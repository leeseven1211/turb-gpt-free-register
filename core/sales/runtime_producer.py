"""销售任务的恢复与定时生产。"""
from __future__ import annotations

from . import runtime


def _lock_owned_shops(shop_ids, owner_id, *, conn):
    owned = {}
    for shop_id in sorted({shop_id for shop_id in shop_ids if shop_id is not None}):
        runtime.jobs.lock(conn, f"shop:{shop_id}")
        shop = conn.get_shop(shop_id)
        if shop and shop["owner_id"] == owner_id:
            owned[shop_id] = shop
    return owned


def enqueue_recoveries():
    owner_id = runtime.service.require_executor()
    runtime.operations.init()
    listing = runtime.store.list_listing_pending(limit=runtime._RECOVERY_BATCH_SIZE, owner_id=owner_id)
    archives = runtime.store.list_archive_pending(limit=runtime._RECOVERY_BATCH_SIZE, owner_id=owner_id)
    if not listing and not archives:
        return 0
    count = 0
    with runtime.sales_scope() as conn:
        runtime.jobs.lock(conn, f"producer:{owner_id}")
        owned = runtime._lock_owned_shops([item["shop_id"] for item in listing + archives], owner_id, conn=conn)
        active = runtime.jobs.active_payloads(conn=conn)
        active_listing = {item_id for row in active if row.get("action") == "list" for item_id in runtime.jobs.item_ids(row)}
        active_archives = {item_id for row in active if row.get("archive_only") for item_id in runtime.jobs.item_ids(row)}
        listing_groups = runtime.defaultdict(list)
        archive_groups = runtime.defaultdict(list)
        for item in listing:
            if item["shop_id"] in owned and item["id"] not in active_listing:
                listing_groups[item["shop_id"], item["product_id"]].append(item)
        for item in archives:
            if ((item["shop_id"] is None or item["shop_id"] in owned)
                    and item["id"] not in active_archives and item["id"] not in active_listing):
                archive_groups[item["shop_id"]].append(item)

        for (shop_id, product_id), items in listing_groups.items():
            ready = runtime._recoverable_items(items, conn=conn, field="sync_status", expected="pending")
            if not ready:
                continue
            runtime.jobs.submit({"action": "list", "shop_id": shop_id, "product_id": product_id,
                         "item_chunks": runtime.jobs.chunks(ready)}, trigger="sales_recovery", conn=conn)
            count += 1
        for shop_id, items in archive_groups.items():
            ready = runtime._recoverable_items(items, conn=conn, field="archive_pending", expected=True)
            if not ready:
                continue
            runtime.jobs.submit({"action": "sync", "archive_only": True, "shop_id": shop_id,
                         "owner_id": owner_id, "item_chunks": runtime.jobs.chunks(ready)},
                        trigger="sales_recovery", conn=conn)
            count += 1
    if count:
        runtime.task_gateway.notify_dispatch()
    return count


def _recoverable_items(items, *, conn, field, expected):
    now = runtime.datetime.now(runtime.timezone.utc)
    targets = {item["id"]: (item["shop_id"], item["product_id"]) for item in items}
    ready = []
    for current in conn.get_items(list(targets)):
        if current[field] != expected or (current["shop_id"], current["product_id"]) != targets[current["id"]]:
            continue
        if current["error_code"] and (now - runtime.datetime.fromisoformat(current["updated_at"])).total_seconds() < runtime._RECOVERY_RETRY_SECONDS:
            continue
        ready.append(current["id"])
    return ready


def _due(shop, now, last_submitted):
    synced = shop["last_synced_at"]
    last_success = runtime.datetime.fromisoformat(synced).timestamp() if synced else 0
    return (now - max(last_success, last_submitted.get(shop["id"], 0))) >= shop["sync_interval"]


def _enqueue_periodic_syncs(last_submitted):
    owner = runtime.service.require_executor()
    now = runtime.datetime.now(runtime.timezone.utc).timestamp()
    candidates = [shop["id"] for shop in runtime.store.list_shops()
                  if shop["owner_id"] == owner and shop["enabled"] and runtime._due(shop, now, last_submitted)]
    if not candidates:
        return
    runtime.operations.init()
    with runtime.sales_scope() as conn:
        runtime.jobs.lock(conn, f"producer:{owner}")
        owned = runtime._lock_owned_shops(candidates, owner, conn=conn)
        active = {
            payload.get("shop_id") for payload in runtime.jobs.active_payloads(conn=conn)
            if payload.get("action") == "sync" and not payload.get("archive_only")
        }
        submitted = []
        for shop_id, shop in owned.items():
            if shop_id not in active and shop["enabled"] and runtime._due(shop, now, last_submitted):
                runtime.jobs.submit({"action": "sync", "shop_id": shop_id}, trigger="scheduled", conn=conn)
                submitted.append(shop_id)
    if submitted:
        last_submitted.update((shop_id, now) for shop_id in submitted)
        runtime.task_gateway.notify_dispatch()
