"""销售条目的预检、状态修改与释放。"""
from __future__ import annotations

from . import service


def _result(item_id, status="", error=None, **fields):
    return {
        "id": item_id,
        "status": status or ("failed" if error else "success"),
        "error_code": error.code if error else "",
        "message": str(error) if error else "",
        **fields,
    }


def _summary(results, **fields):
    errors = [row for row in results if row["error_code"]]
    summary = {
        "items": results, "total": len(results), "success_count": len(results) - len(errors),
        "failed_count": len(errors),
        "listed_count": sum(row["status"] == "listed" and not row["error_code"] for row in results),
        "sold_count": sum(row["status"] == "sold" and not row["error_code"] for row in results),
        **fields,
    }
    if errors:
        summary.update(error_code=errors[0]["error_code"], error_message=errors[0]["message"])
    return summary


def _missing_account():
    return service.SalesError("source_account_not_found", "来源账号不存在", 404)


def add_accounts(source_id, account_ids):
    requested = service.jobs.ids(account_ids)
    snapshot = service._source_record(source_id)
    source = service.account_source(snapshot)
    by_id = {}
    results = {}
    for group in service.jobs.chunks(requested):
        try:
            by_id.update({account["id"]: account for account in source.accounts(group)})
        except service.SalesError as error:
            for account_id in group:
                results[account_id] = service._result(account_id, error=error, account_id=account_id)
    with service.sales_scope() as conn:
        service.jobs.lock(conn, "source-settings")
        current = service._source_record(source_id, conn=conn)
        if any(current[key] != snapshot[key] for key in ("kind", "base_url", "auth_env")):
            raise service.SalesError("source_configuration_changed", "来源配置已变更，请重新读取账号", 409)
        for account_id in requested:
            if account_id in results:
                continue
            account = by_id.get(account_id)
            if account is None:
                results[account_id] = service._result(account_id, error=service._missing_account(), account_id=account_id)
                continue
            try:
                item = conn.add_item(
                    source_id=source_id, account_id=account_id, email=account["email"],
                    plan=account.get("plan", ""), restore_released=True,
                )
            except service.SalesError as error:
                results[account_id] = service._result(account_id, error=error, account_id=account_id)
                continue
            results[account_id] = service._result(item["id"], item["status"], account_id=account_id)
    return service._summary([results[account_id] for account_id in requested])


def _status_changes(data):
    if data.get("status") not in {"for_sale", "listed", "sold"}:
        raise service.SalesError("sales_invalid_status", "销售状态必须是待售、已上架或已售出")
    changes = {"status": data["status"]}
    for field, maximum in (("channel", 120), ("note", 2000), ("currency", 16)):
        if field in data:
            value = data[field]
            if not isinstance(value, str) or len(value) > maximum or "\x00" in value:
                raise service.SalesError("sales_invalid_field", f"{field} 格式不正确")
            changes[field] = value.strip()
    if "price" in data:
        value = data["price"]
        if value is None:
            changes["price"] = None
        else:
            try:
                price = service.Decimal(str(value))
                if not price.is_finite() or not 0 <= price < 10**12:
                    raise ValueError
            except (ValueError, service.InvalidOperation):
                raise service.SalesError("sales_invalid_price", "价格必须是有限的非负金额") from None
            changes["price"] = price
    if "sold_at" in data:
        try:
            raw_time = data["sold_at"]
            sold_at = service.datetime.fromisoformat(raw_time) if raw_time is not None else None
            if sold_at is not None and sold_at.tzinfo is None:
                sold_at = sold_at.astimezone()
        except (TypeError, ValueError):
            raise service.SalesError("sales_invalid_sold_at", "sold_at 必须是日期时间") from None
        changes["sold_at"] = sold_at
    return changes


def change_status(data):
    requested = service.jobs.ids(data.get("item_ids"))
    changes = service._status_changes(data)
    results = []
    service.require_executor()
    for item_id in requested:
        try:
            with service.jobs.transaction() as conn:
                snapshot = conn.get_item(item_id)
                if snapshot is None:
                    raise service.SalesError("item_not_found", "销售条目不存在", 404)
                if snapshot["shop_id"] is not None:
                    service.jobs.lock(conn, f"shop:{snapshot['shop_id']}")
                    service.require_shop(snapshot["shop_id"], conn=conn)
                item = conn.get_item(item_id, private=True, for_update=True)
                if item is None:
                    raise service.SalesError("item_not_found", "销售条目不存在", 404)
                service.store.require_unreleased(item)
                if item["shop_id"] != snapshot["shop_id"]:
                    raise service.SalesError("listing_intent_changed", "条目上架目标已变化，请重新操作", 409)
                if (changes["status"] == "for_sale" and item.get("listing_binding")
                        and item["sync_status"] in {"pending", "paused"}):
                    raise service.SalesError("listing_intent_active", "条目存在尚未确认的上架意图，请在任务中心处理", 409)
                update = dict(changes)
                updated = conn.patch_item(item_id, update, event="manual_status")
            results.append(service._result(item_id, updated["status"]))
        except service.SalesError as error:
            results.append(service._result(item_id, error=error))
    return service._summary(results)


def release_items(item_ids):
    """只释放已从平台撤回且没有成交事实的条目，不改变来源账号。"""
    requested = service.jobs.ids(item_ids)
    service.require_executor()
    service.operations.init()
    results = []
    with service.sales_scope() as conn:
        snapshots = {item["id"]: item for item in conn.get_items(requested)}
        # 同店提交与周期同步也持此锁；整批回读期间不允许插入新的销售任务。
        for shop_id in sorted({item["shop_id"] for item in snapshots.values() if item["shop_id"] is not None}):
            service.jobs.lock(conn, f"shop:{shop_id}")
        active = service.jobs.active_payloads(conn=conn)
        facts_cache = {}
        for item_id in requested:
            try:
                with conn.savepoint():
                    item = conn.get_item(item_id, private=True, for_update=True)
                    if item is None:
                        raise service.SalesError("item_not_found", "销售条目不存在", 404)
                    if item["sync_status"] == "released":
                        results.append(service._result(item_id, "released"))
                        continue
                    snapshot = snapshots[item_id]
                    if item["shop_id"] != snapshot["shop_id"]:
                        raise service.SalesError("listing_intent_changed", "条目上架目标已变化，请重新操作", 409)
                    service.store.require_unsold(item)
                    if any((item["shop_id"] is not None and payload.get("shop_id") == item["shop_id"])
                           or item_id in service.jobs.item_ids(payload) for payload in active):
                        raise service.SalesError("sales_release_busy", "店铺仍有活动销售任务，请在任务结束后释放", 409)
                    if item["shop_id"] is not None:
                        shop = service.require_shop(item["shop_id"], conn=conn, allow_archived=True)
                        product = service._product(shop["id"], item["product_id"], conn=conn)
                        if item.get("listing_binding") and item["listing_binding"] != service.binding(shop, product):
                            raise service.SalesError("listing_target_changed", "原上架商品或商户标识已变更", 409)
                        key = (shop["id"], product["id"])
                        if key not in facts_cache:
                            adapter, _ = service._checked_adapter(shop)
                            inventory = adapter.inventory(product["external_product_id"])
                            orders = adapter.orders()
                            facts_cache[key] = (service.matching.ShopFacts(product, inventory, orders), {
                                service.matching.fingerprint(line) for order in orders for line in order["cards"]
                                if service.matching.delivery_email(line)
                            })
                        facts, order_materials = facts_cache[key]
                        fact = facts.by_material.get(item["fingerprint"])
                        if (item["fingerprint"] in order_materials
                                or (fact is not None and fact.confirmable()[1])):
                            raise service.SalesError("sales_release_sold", "平台已有成交或交付事实，不能释放", 409)
                        if ((item["external_inventory_id"] and item["external_inventory_id"] in facts.by_inventory_id)
                                or (fact is not None and fact.inventory_rows)):
                            raise service.SalesError("sales_release_inventory_present", "平台库存仍存在，请先撤回并确认", 409)
                    source = service._source(item["source_id"])
                    account = next((row for row in source.accounts([item["account_id"]])
                                    if row["id"] == item["account_id"]), None)
                    if account is None:
                        raise service._missing_account()
                    if service.matching.email_key(account["email"]) != service.matching.email_key(item["email"]):
                        raise service.SalesError("listing_material_email_mismatch", "来源账号邮箱与销售条目不一致", 409)
                    conn.release_item(item_id, archived=bool(account["archived"]))
                    results.append(service._result(item_id, "released"))
            except service.SalesError as error:
                results.append(service._result(item_id, error=error))
    return service._summary(results, released_count=sum(row["status"] == "released" for row in results))
