"""冻结资料与远端回执确认。"""
from __future__ import annotations

from . import service


def _frozen_material(item):
    try:
        line = service.decrypt_private_text(item["delivery_ciphertext"])
    except service.RuntimeConfigStoreError:
        raise service.SalesError("listing_decryption_failed", "无法解密冻结的上架材料", 503) from None
    if not service.matching.delivery_email(line) or service.matching.fingerprint(line) != item["fingerprint"]:
        raise service.SalesError("listing_material_changed", "冻结材料校验失败", 409)
    return line


def _inventory_facts(adapter, product):
    service.jobs.checkpoint()
    operation = "sales_inventory_readback"
    try:
        inventory = adapter.inventory(product["external_product_id"])
        service.jobs.diagnostic_action(operation, submission="submitted", response="received", business_result="confirmed_success")
        service.jobs.checkpoint()
        operation = "sales_orders_query"
        orders = adapter.orders()
        service.jobs.diagnostic_action(operation, submission="submitted", response="received", business_result="confirmed_success")
    except service.SalesError as error:
        error.sales_readback_operation = operation
        raise
    return service.matching.ShopFacts(product, inventory, orders)


def _confirm(item, shop, product, fact, *, archive, conn):
    inventory_id, sold, order = fact.confirmable()
    confirmed = conn.confirm_inventory(
        item["id"], shop_id=shop["id"], product_id=product["id"], external_inventory_id=inventory_id,
        sold=sold, order_ref=order["order_ref"] if order else "",
        order_amount=order["amount"] if order else None, paid_at=order["paid_at"] if order else None,
        archive=archive,
    )
    if order:
        confirmed = service._record_order(confirmed, shop, order, conn=conn)
    return confirmed


def _record_order(item, shop, order, *, conn):
    if conn is None:
        with service.sales_scope() as own:
            return service._record_order(item, shop, order, conn=own)
    current = conn.get_item(item["id"], private=True, for_update=True)
    if current is None:
        raise service.SalesError("item_not_found", "销售条目不存在", 404)
    changes = {"order_status": order["status"]}
    if current.get("order_amount") is None and order.get("amount") is not None:
        changes["order_amount"] = order["amount"]
    if current.get("paid_at") is None and order.get("paid_at") is not None:
        changes["paid_at"] = order["paid_at"]
    return conn.patch_item(item["id"], changes, event="order_status")


def _record_listing_error(item, shop, product, error):
    with service.jobs.transaction() as conn:
        service._same_shop(shop, conn=conn)
        current = conn.get_item(item["id"], private=True, for_update=True)
        if (current is not None and current["shop_id"] == shop["id"] and current["product_id"] == product["id"]
                and current["fingerprint"] == item["fingerprint"] and current["sync_status"] == "pending"):
            conn.patch_item(item["id"], {"error_code": error.code, "error_message": str(error)},
                             event="listing_retry_pending")
    return service._result(item["id"], error=error)


def _confirm_listing(items, shop, product, facts, results):
    missing = []
    for item in items:
        fact = facts.by_material.get(item["fingerprint"])
        if fact is None:
            missing.append(item)
            continue
        try:
            with service.jobs.transaction() as conn:
                service._same_shop(shop, conn=conn)
                service._same_product(shop, product, conn=conn)
                confirmed = service._confirm(item, shop, product, fact, archive=False, conn=conn)
            results[item["id"]] = service._result(item["id"], confirmed["status"])
        except service.SalesError as error:
            service.jobs.diagnostic_issue(error, operation="sales_listing_save", stage="sales_listing")
            results[item["id"]] = service._record_listing_error(item, shop, product, error)
    return missing
