#!/usr/bin/env python3
"""预览或执行指定重复库存的撤回和销售映射校正。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.sales import jobs, matching, service, store
from core.sales.errors import SalesError
from core.storage import records


def _manifest(value):
    if not isinstance(value, dict) or set(value) != {
        "shop_id", "retain_product_id", "remove_product_id", "moves",
    }:
        raise SalesError("sales_invalid_body", "去重清单字段不完整")
    for key in ("shop_id", "retain_product_id", "remove_product_id"):
        jobs.positive_id(value[key])
    if value["retain_product_id"] == value["remove_product_id"]:
        raise SalesError("listing_state_conflict", "保留商品与撤回商品必须不同", 409)
    moves = value["moves"]
    if not isinstance(moves, list) or not moves:
        raise SalesError("sales_invalid_ids", "去重清单不能为空")
    for move in moves:
        if not isinstance(move, dict) or set(move) != {"item_id", "from_inventory_id", "to_inventory_id"}:
            raise SalesError("sales_invalid_body", "去重条目字段不完整")
        jobs.positive_id(move["item_id"])
        for field in ("from_inventory_id", "to_inventory_id"):
            if not isinstance(move[field], str) or not move[field].isascii() or not move[field].isdigit():
                raise SalesError("sales_invalid_ids", "库存编号必须是正整数文本")
            jobs.positive_id(int(move[field]))
    for field in ("item_id", "from_inventory_id", "to_inventory_id"):
        if len({move[field] for move in moves}) != len(moves):
            raise SalesError("sales_invalid_ids", "去重清单不能重复指定条目或库存")
    return value


def _observe(adapter, products):
    inventory = {key: adapter.inventory(product["external_product_id"]) for key, product in products.items()}
    return inventory, adapter.orders()


def _verify(moves, items, inventory, orders, products):
    """整批核对后才允许逐条撤库存；不会输出账号资料或指纹。"""
    by_id = {key: {row["external_inventory_id"]: row for row in rows} for key, rows in inventory.items()}
    order_materials = {matching.fingerprint(line) for order in orders for line in order["cards"]}
    for move in moves:
        item = items.get(move["item_id"])
        if item is None:
            raise SalesError("item_not_found", "销售条目不存在", 404)
        store.require_unreleased(item)
        store.require_unsold(item)
        if item["status"] != "listed" or item["sync_status"] != "idle":
            raise SalesError("listing_state_conflict", "条目仍有未完成上架或其他状态变更", 409)
        if item["product_id"] == products["remove"]["id"]:
            expected_inventory = move["from_inventory_id"]
        elif item["product_id"] == products["retain"]["id"]:
            expected_inventory = move["to_inventory_id"]
        else:
            raise SalesError("listing_target_immutable", "销售条目不属于清单商品", 409)
        if item["shop_id"] != products["retain"]["shop_id"] or item["external_inventory_id"] != expected_inventory:
            raise SalesError("listing_target_immutable", "销售条目归属与清单不一致", 409)
        line = service._frozen_material(item)
        if item["fingerprint"] in order_materials:
            raise SalesError("sales_release_sold", "平台已有成交或交付事实，不能去重迁移", 409)
        for key, field in (("retain", "to_inventory_id"), ("remove", "from_inventory_id")):
            row = by_id[key].get(move[field])
            same_material = [candidate for candidate in inventory[key] if candidate["content"] == line]
            if row is None and key == "remove":
                if same_material:
                    raise SalesError("listing_inventory_conflict", "撤回商品仍有同材料的其他库存编号", 409)
                continue
            if row is None or row["content"] != line:
                raise SalesError("listing_material_changed", "平台交付资料与冻结材料不一致", 409)
            if row["status"] != "available":
                raise SalesError("sales_release_sold", "平台库存已经售出，不能去重迁移", 409)
            if len(same_material) != 1:
                raise SalesError("listing_inventory_conflict", "同一商品的交付资料存在额外重复库存", 409)
    return by_id


def reconcile(manifest, *, apply=False):
    manifest = _manifest(manifest)
    shop = service.require_shop(manifest["shop_id"])
    products = {
        "retain": service._product(shop["id"], manifest["retain_product_id"]),
        "remove": service._product(shop["id"], manifest["remove_product_id"]),
    }
    with records.transaction() as conn:
        service._same_shop(shop, conn=conn)
        if any(payload.get("shop_id") == shop["id"] for payload in jobs.active_payloads(conn=conn)):
            raise SalesError("sales_release_busy", "店铺仍有活动销售任务，请待任务结束后重试", 409)
        for product in products.values():
            service._same_product(shop, product, conn=conn)
        items = {move["item_id"]: store.get_item(move["item_id"], private=True, conn=conn, for_update=True)
                 for move in sorted(manifest["moves"], key=lambda move: move["item_id"])}
        expected_owners = {move[field]: move["item_id"] for move in manifest["moves"]
                           for field in ("from_inventory_id", "to_inventory_id")}
        mapped = store.find_inventory_items(shop["id"], inventory_ids=list(expected_owners), conn=conn)
        if any(row["id"] != expected_owners[row["external_inventory_id"]] for row in mapped):
            raise SalesError("external_inventory_conflict", "清单库存已关联其他销售条目", 409)
        for item in items.values():
            if item and item.get("listing_binding"):
                current_product = next((p for p in products.values() if p["id"] == item["product_id"]), None)
                if current_product is None or item["listing_binding"] != service.binding(shop, current_product):
                    raise SalesError("listing_target_changed", "原销售绑定与当前商户商品不一致", 409)
        adapter, _ = service._checked_adapter(shop)
        observed_products = {row["external_product_id"]: row for row in adapter.products()}
        for product in products.values():
            actual = observed_products.get(product["external_product_id"])
            if actual is None or actual["goods_key"] != product["goods_key"]:
                raise SalesError("listing_target_changed", "平台商品标识已经变化", 409)
        inventory, orders = _observe(adapter, products)
        by_id = _verify(manifest["moves"], items, inventory, orders, products)
        counts = {key: sum(row["status"] == "available" for row in rows) for key, rows in inventory.items()}
        if counts["retain"] > counts["remove"]:
            raise SalesError("listing_state_conflict", "保留商品库存多于撤回商品，请重新核对分配", 409)
        result = {"applied": apply, "shop_id": shop["id"], "available_before": counts,
                  "retain_product": products["retain"]["name"], "remove_product": products["remove"]["name"],
                  "moves": manifest["moves"], "withdrawn_inventory_ids": []}
        if not apply:
            return result
        for move in manifest["moves"]:
            # 本地锁不覆盖平台买家；每次撤回前重新核对库存与订单，避免复用整批旧快照。
            current_inventory, current_orders = _observe(adapter, products)
            by_id = _verify(manifest["moves"], items, current_inventory, current_orders, products)
            if move["from_inventory_id"] not in by_id["remove"]:
                continue
            try:
                response = adapter._request("/merchantApi/goodsCardStorage/delete", {
                    "goods_id": int(products["remove"]["external_product_id"]),
                    "id": int(move["from_inventory_id"]),
                })
                if response.get("code") not in (1, "1"):
                    raise SalesError("shop_protocol_error", "平台拒绝撤回指定库存", 409)
            except SalesError:
                # 写请求不重发；丢失回执时只回读确认，仍存在则保留原分类供重跑。
                remaining = adapter.inventory(products["remove"]["external_product_id"])
                if any(row["external_inventory_id"] == move["from_inventory_id"] for row in remaining):
                    raise
            result["withdrawn_inventory_ids"].append(move["from_inventory_id"])
        inventory, orders = _observe(adapter, products)
        by_id = _verify(manifest["moves"], items, inventory, orders, products)
        if any(move["from_inventory_id"] in by_id["remove"] for move in manifest["moves"]):
            raise SalesError("listing_inventory_unconfirmed", "回读尚未确认旧库存撤回", 409)
        for move in manifest["moves"]:
            item = items[move["item_id"]]
            store.reconcile_inventory_target(
                item["id"], expected_product_id=products["remove"]["id"],
                expected_inventory_id=move["from_inventory_id"], expected_fingerprint=item["fingerprint"],
                product_id=products["retain"]["id"], external_inventory_id=move["to_inventory_id"],
                binding=service.binding(shop, products["retain"]), conn=conn,
            )
        result["available_after"] = {
            key: sum(row["status"] == "available" for row in rows) for key, rows in inventory.items()
        }
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path, help="只含条目、商品、库存编号的去重清单")
    parser.add_argument("--apply", action="store_true", help="按清单撤回重复库存并原子校正本系统映射")
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        result = reconcile(manifest, apply=args.apply)
    except SalesError as error:
        print(json.dumps({"ok": False, "error_code": error.code, "error": str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
