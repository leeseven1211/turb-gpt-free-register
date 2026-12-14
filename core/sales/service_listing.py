"""上架执行及库存回读。"""
from __future__ import annotations

from . import service


def execute_listing(shop_id, product_id, item_ids):
    requested = service.jobs.ids(item_ids)
    shop = service.require_shop(shop_id)
    product = service._product(shop_id, product_id)
    target = service.binding(shop, product)
    snapshot = {item["id"]: item for item in service.store.get_items(requested, private=True)}
    pending = []
    results = {}
    for item_id in requested:
        item = snapshot.get(item_id)
        if item is not None and item["sync_status"] == "released":
            results[item_id] = service._result(item_id, error=service.SalesError("sales_item_released", "条目已释放，不再参与销售", 409))
        elif item is None or (item["shop_id"], item["product_id"]) != (shop_id, product_id) or not item["fingerprint"]:
            results[item_id] = service._result(item_id, error=service.SalesError("listing_intent_missing", "找不到原上架意图", 409))
        elif item.get("external_inventory_id") or item.get("order_ref"):
            results[item_id] = service._result(item_id, item["status"])
        elif not item.get("listing_binding"):
            results[item_id] = service._result(item_id, error=service.SalesError("listing_intent_missing", "找不到原上架意图", 409))
        elif item["listing_binding"] != target:
            error = service.SalesError("listing_target_changed", "原上架商品或商户标识已变更", 409)
            service.jobs.diagnostic_issue(error, operation="sales_preflight", stage="sales_listing")
            results[item_id] = service._record_listing_error(item, shop, product, error)
        else:
            pending.append(item)
    if pending:
        service._execute_pending(pending, shop, product, results)
    archives = service.process_archives(item_ids=requested)
    archive_issues = {row["id"]: row for row in archives["items"] if row["error_code"]}
    for item_id, issue in archive_issues.items():
        if item_id in results:
            results[item_id].update(archive_error_code=issue["error_code"], archive_message=issue["message"])
    result = service._summary([results[item_id] for item_id in requested],
                      archived_count=archives["archived_count"], archive_failed_count=archives["failed_count"])
    if archive_issues and not result["failed_count"]:
        result.update(error_code=archives["error_code"], error_message=archives["error_message"])
    return result


def _execute_pending(pending, shop, product, results):
    try:
        adapter, _ = service._checked_adapter(shop)
    except service.SalesError as error:
        service.jobs.diagnostic_issue(error, operation="sales_shop_verify", stage="sales_listing")
        service._store_shop_error(shop, error)
        for item in pending:
            results[item["id"]] = service._record_listing_error(item, shop, product, error)
        if error.code == "shop_identity_mismatch":
            raise
        return
    service.jobs.checkpoint()
    operation = "sales_product_query"
    try:
        products = adapter.products()
        if not any(row["external_product_id"] == product["external_product_id"]
                   and row["goods_key"] == product["goods_key"] for row in products):
            raise service.SalesError("listing_target_changed", "店铺商品与冻结目标不一致", 409)
        operation = "sales_inventory_readback"
        facts = service._inventory_facts(adapter, product)
    except service.SalesError as error:
        operation = getattr(error, "sales_readback_operation", operation)
        service.jobs.diagnostic_action(operation, error=error)
        service.jobs.diagnostic_issue(error, operation=operation, stage="sales_listing")
        for item in pending:
            results[item["id"]] = service._record_listing_error(item, shop, product, error)
        return
    missing = service._confirm_listing(pending, shop, product, facts, results)
    for group in service.jobs.chunks(missing):
        service._import_missing(group, shop, product, adapter, results)


def _import_missing(group, shop, product, adapter, results):
    candidates = []
    lines = []
    with service.jobs.transaction() as conn:
        service._same_shop(shop, conn=conn)
        service._same_product(shop, product, conn=conn)
        for item in group:
            current = (conn or service.store).get_item(item["id"], private=True, for_update=True)
            if (current and current["sync_status"] == "pending" and current["status"] != "sold"
                    and current.get("listing_binding") == item["listing_binding"]):
                try:
                    lines.append(service._frozen_material(current))
                except service.SalesError as error:
                    service.jobs.diagnostic_issue(error, operation="sales_preflight", stage="sales_listing")
                    results[item["id"]] = service._result(item["id"], error=error)
                else:
                    candidates.append(current)
            elif current and (current.get("external_inventory_id") or current.get("order_ref")):
                results[item["id"]] = service._result(item["id"], current["status"])
            else:
                results[item["id"]] = service._result(item["id"], error=service.SalesError("listing_intent_changed", "原上架意图已变化", 409))
    service.jobs.checkpoint()
    if not candidates:
        return
    write_error = None
    try:
        adapter.import_inventory(product["external_product_id"], lines)
    except service.SalesError as error:
        write_error = error
        service.jobs.diagnostic_action("sales_inventory_import", error=error)
    else:
        service.jobs.diagnostic_action("sales_inventory_import", submission="submitted", response="received")
    try:
        facts = service._inventory_facts(adapter, product)
    except service.SalesError as error:
        operation = getattr(error, "sales_readback_operation", "sales_inventory_readback")
        service.jobs.diagnostic_action(operation, error=error)
        service.jobs.diagnostic_issue(error, operation=operation, stage="sales_listing")
        if write_error is not None:
            service.jobs.diagnostic_issue(write_error, operation="sales_inventory_import", stage="sales_listing", relation="issue")
        for item in candidates:
            results[item["id"]] = service._record_listing_error(item, shop, product, error)
        return
    missing = service._confirm_listing(candidates, shop, product, facts, results)
    service.jobs.diagnostic_action("sales_inventory_readback", submission="submitted", response="received",
                           business_result="unconfirmed" if missing else "confirmed_success")
    error = write_error or service.SalesError("listing_inventory_unconfirmed", "店铺回读尚未确认此条库存，请重试", 409)
    if missing:
        service.jobs.diagnostic_issue(error, operation="sales_inventory_import" if write_error else "sales_inventory_readback", stage="sales_listing")
    elif write_error is not None:
        service.jobs.diagnostic_issue(write_error, operation="sales_inventory_import", stage="sales_listing", relation="recovered")
    for item in missing:
        results[item["id"]] = service._record_listing_error(item, shop, product, error)
