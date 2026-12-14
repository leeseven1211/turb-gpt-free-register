"""账号归档与店铺同步入口。"""
from __future__ import annotations

from . import service


def _archive_item(item, current_owner):
    item_id = item["id"]
    with service.jobs.transaction() as conn:
        shop = service.require_shop(item["shop_id"], conn=conn, allow_archived=True) if item["shop_id"] else None
        if shop:
            service._same_shop(shop, conn=conn, allow_archived=True)
        item = conn.get_item(item_id, private=True, for_update=True)
        if item is None or not item["archive_pending"]:
            return None
        if item["shop_id"] != (shop["id"] if shop else None):
            return None
        if not shop and item.get("archive_owner_id") != current_owner:
            return None
        conn.patch_item(item_id, {"archive_pending": False, "archive_owner_id": ""},
                         event="archive_cancelled")
    return service._result(item_id, "archive_cancelled")


def process_archives(*, limit=100, item_ids=None):
    current_owner = service.require_executor()
    items = (service.store.list_archive_pending(limit=limit, owner_id=current_owner) if item_ids is None
             else service.store.get_items(item_ids))
    results = []
    for item in items:
        service.jobs.checkpoint()
        try:
            result = service._archive_item(item, current_owner)
        except service.SalesError as error:
            service.jobs.archive_diagnostic_issue(error, operation="sales_listing_save")
            result = service._result(item["id"], error=error)
        if result is not None:
            results.append(result)
    return service._summary(results, archived_count=0,
                    cancelled_count=sum(row["status"] == "archive_cancelled" for row in results))


def execute_sync(shop_id):
    from .history import synchronize

    return synchronize(shop_id)
