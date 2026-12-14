"""店铺检查、上架冻结与持久请求受理。"""
from __future__ import annotations

from . import service


def _checked_adapter(shop):
    service.jobs.checkpoint()
    adapter = service.shop_adapter(shop)
    info = adapter.check()
    external_id = str(info.get("external_shop_id") or "")
    if not external_id or (shop["external_shop_id"] and shop["external_shop_id"] != external_id):
        raise service.SalesError("shop_identity_mismatch", "店铺返回的商户身份与已绑定商户不一致", 409)
    return adapter, info


def _refresh_products(shop, info, products):
    with service.jobs.transaction() as conn:
        service._same_shop(shop, conn=conn)
        refreshed = conn.patch_shop(shop["id"], {
            "external_shop_id": str(info["external_shop_id"]), "error_code": "", "error_message": "",
        })
        conn.replace_products(shop["id"], products)
    return refreshed


def _store_shop_error(shop, error):
    with service.jobs.transaction() as conn:
        service._same_shop(shop, conn=conn)
        conn.patch_shop(shop["id"], {"error_code": error.code, "error_message": str(error)})


def check_shop(shop_id):
    shop = service.require_shop(shop_id)
    try:
        adapter, info = service._checked_adapter(shop)
        products = adapter.products()
        updated = service._refresh_products(shop, info, products)
    except service.SalesError as error:
        service._store_shop_error(shop, error)
        raise
    return {
        "shop": updated, "external_shop_id": updated["external_shop_id"],
        "capabilities": info.get("capabilities", {}), "product_count": len(products),
    }


def _preflight(snapshot, shop_id, product_id):
    materials = {}
    errors = {}
    source_targets = service.defaultdict(list)
    for item in snapshot.values():
        item_id = item["id"]
        if item["sync_status"] == "released":
            errors[item_id] = service.SalesError("sales_item_released", "条目已释放，不再参与销售", 409)
        elif item["fingerprint"]:
            if (item["shop_id"], item["product_id"]) != (shop_id, product_id):
                errors[item_id] = service.SalesError("listing_target_immutable", "已有上架目标，不能改派商品", 409)
        elif item["status"] != "for_sale" or item["order_ref"] or item["external_inventory_id"]:
            errors[item_id] = service.SalesError("listing_state_conflict", "条目已有销售归属，不能重新上架", 409)
        else:
            source_targets[item["source_id"]].append(item)
    for source_id, items in source_targets.items():
        try:
            source = service._source(source_id)
        except service.SalesError as error:
            errors.update((item["id"], error) for item in items)
            continue
        for group in service.jobs.chunks(items):
            try:
                accounts = {a["id"]: a for a in source.accounts([item["account_id"] for item in group])}
            except service.SalesError as error:
                errors.update((item["id"], error) for item in group)
                continue
            for item in group:
                account = accounts.get(item["account_id"])
                try:
                    if account is None:
                        raise service._missing_account()
                    line = service.matching.account_material(account)
                    materials[item["id"]] = (service.matching.fingerprint(line), service._encrypt(line))
                except service.SalesError as error:
                    errors[item["id"]] = error
    return materials, errors


def _encrypt(line):
    try:
        return service.encrypt_private_text(line)
    except service.RuntimeConfigStoreError:
        raise service.SalesError("listing_encryption_unavailable", "交付材料加密失败，请检查配置主密钥", 503) from None


def _request_receipt(source_id, intent):
    with service.sales_scope() as conn:
        return service.jobs.receipt(source_id, intent, conn=conn)


def submit_listing(shop_id, product_id, item_ids, request_key):
    if request_key is None:
        raise service.SalesError("sales_invalid_request_key", "上架请求需要 request_key")
    requested = service.jobs.ids(item_ids)
    shop = service.require_shop(shop_id)
    product = service._product(shop_id, product_id)
    source_id = service.jobs.request_id(request_key)
    intent = service.jobs.digest(["list", shop_id, product_id, requested])
    service.operations.init()
    prior = service._request_receipt(source_id, intent)
    if prior:
        return prior
    if not shop["external_shop_id"] or not product["goods_key"]:
        raise service.SalesError("listing_target_unbound", "上架前请先检查店铺连接并同步商品", 409)
    snapshot = {item["id"]: item for item in service.store.get_items(requested, private=True)}
    materials, errors = service._preflight(snapshot, shop_id, product_id)

    with service.sales_scope() as conn:
        service.jobs.lock(conn, f"request:{source_id}")
        prior = service.jobs.receipt(source_id, intent, conn=conn)
        if prior:
            return prior
        service._same_shop(shop, conn=conn)
        current_product = service._same_product(shop, product, conn=conn)
        target = service.binding(shop, product)
        if current_product["status"] == "unavailable":
            raise service.SalesError("sales_product_unavailable", "商品已从店铺商品列表中消失", 409)
        results, accepted = service._freeze_batch(requested, shop_id, product_id, target, materials, errors, conn=conn)
        preflight = service._summary(results)
        receipt = service.jobs.submit({
            "action": "list", "shop_id": shop_id, "product_id": product_id,
            "item_chunks": service.jobs.chunks(accepted),
            "intent_digest": intent, "preflight": service.jobs.pack_result(preflight),
        }, source_id=source_id, conn=conn)
    service.task_gateway.notify_dispatch()
    return {**receipt, **preflight}


def _freeze_batch(requested, shop_id, product_id, target, materials, errors, *, conn):
    results = []
    accepted = []
    for item_id in requested:
        try:
            with conn.savepoint():
                item = conn.get_item(item_id, private=True, for_update=True)
                if item is None:
                    raise service.SalesError("item_not_found", "销售条目不存在", 404)
                service.store.require_unreleased(item)
                if item["fingerprint"]:
                    if (item["shop_id"], item["product_id"]) != (shop_id, product_id):
                        raise service.SalesError("listing_target_immutable", "已有上架目标，不能改派商品", 409)
                    frozen_target = item.get("listing_binding")
                    if frozen_target and frozen_target != target:
                        raise service.SalesError("listing_target_changed", "原上架商品或商户标识已变更", 409)
                    if not frozen_target and not (item["external_inventory_id"] or item["order_ref"]):
                        raise service.SalesError("listing_intent_missing", "找不到原上架意图", 409)
                    if item["sync_status"] == "paused":
                        conn.patch_item(item_id, {"sync_status": "pending"}, event="listing_resumed")
                else:
                    if item_id in errors:
                        raise errors[item_id]
                    if item_id not in materials:
                        raise service.SalesError("listing_material_unavailable", "尚未取得交付资料，请重试", 409)
                    material_hash, encrypted = materials[item_id]
                    conn.freeze_listing(
                        item_id, shop_id=shop_id, product_id=product_id, fingerprint=material_hash,
                        delivery_ciphertext=encrypted, binding=target,
                    )
                accepted.append(item_id)
        except service.SalesError as error:
            results.append(service._result(item_id, error=error))
        else:
            results.append(service._result(item_id, "queued"))
    return results, accepted


def submit_sync(shop_id, request_key=None):
    shop = service.require_shop(shop_id)
    service.operations.init()
    source_id = service.jobs.request_id(request_key)
    intent = service.jobs.digest(["sync", shop_id])
    with service.sales_scope() as conn:
        service.jobs.lock(conn, f"request:{source_id}")
        prior = service.jobs.receipt(source_id, intent, conn=conn)
        if prior:
            return prior
        service._same_shop(shop, conn=conn)
        receipt = service.jobs.submit({
            "action": "sync", "shop_id": shop_id, "intent_digest": intent,
        }, source_id=source_id, conn=conn)
    service.task_gateway.notify_dispatch()
    return receipt
