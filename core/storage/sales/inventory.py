"""挂牌冻结、库存确认与归属校正。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from core.sales.errors import _error
from core.sales.item_policy import require_unreleased, require_unsold
from core.storage import records
from core.storage.sales.db import _table, _tx, _validate_bool
from core.storage.sales.events import _insert_event
from core.storage.sales.item_reads import _get_item_with_cursor, _public_row


def _now() -> datetime:
    return datetime.now(timezone.utc)


def freeze_listing(
    item_id: int,
    *,
    shop_id: int,
    product_id: int,
    fingerprint: str,
    delivery_ciphertext: str,
    binding: dict | None = None,
    historical: bool = False,
    conn=None,
) -> dict:
    fingerprint = str(fingerprint or "").strip()
    if not fingerprint:
        raise _error("invalid_field", "fingerprint 不能为空")
    if binding is not None:
        if not isinstance(binding, dict):
            raise _error("invalid_field", "listing binding 必须是对象")
        allowed_binding = {"external_shop_id", "external_product_id", "goods_key"}
        if set(binding) - allowed_binding:
            raise _error("invalid_field", "listing binding 包含不支持的字段")
        binding = {
            key: str(binding.get(key) or "")
            for key in allowed_binding
        }
        if not all(binding.values()):
            raise _error("invalid_field", "listing binding 字段必须完整")
    if historical and binding is not None:
        raise _error("invalid_field", "历史接管不能提供 listing binding")
    with _tx(conn) as tx, tx.cursor() as cur:
        row = _get_item_with_cursor(cur, item_id, private=True, for_update=True)
        if row is None:
            raise _error("item_not_found", f"条目不存在: {item_id}", 404)
        require_unreleased(row)
        cur.execute(
            f"SELECT id FROM {_table('sales_products')} WHERE id=%s AND shop_id=%s",
            (product_id, shop_id),
        )
        if cur.fetchone() is None:
            raise _error("product_shop_mismatch", "商品不属于目标店铺")
        if row["status"] == "sold" and not historical:
            raise _error("sold_listing_immutable", "已售出条目不能再次上架")
        if historical:
            if any(row.get(field) for field in (
                "shop_id", "product_id", "external_inventory_id", "order_ref",
                "fingerprint", "delivery_ciphertext",
            )):
                raise _error("historical_listing_already_bound", "历史条目已有销售归属")
        if row.get("listing_binding") and binding and row["listing_binding"] != binding:
            raise _error("listing_binding_immutable", "已有商品绑定不能改写")
        same_target = row["shop_id"] == shop_id and row["product_id"] == product_id
        if row["status"] == "listed" and not same_target and not historical:
            raise _error("listing_target_immutable", "已上架条目不能改派店铺或商品")
        has_frozen_material = bool(row.get("fingerprint") or row.get("delivery_ciphertext"))
        if has_frozen_material and row["shop_id"] is not None and not same_target:
            raise _error("listing_target_immutable", "已有上架意图不能改派店铺或商品")
        if row.get("fingerprint") and row["fingerprint"] != fingerprint:
            raise _error("listing_material_immutable", "重跑不能替换原交付材料")
        effective_fingerprint = row.get("fingerprint") or fingerprint
        effective_ciphertext = (
            row.get("delivery_ciphertext")
            if row.get("delivery_ciphertext") is not None
            else delivery_ciphertext
        )
        records.advisory_xact_lock(tx, f"sales-fingerprint:{fingerprint}")
        cur.execute(
            f"SELECT id FROM {_table('sales_items')} WHERE fingerprint=%s AND id<>%s FOR UPDATE",
            (fingerprint, item_id),
        )
        if cur.fetchone() is not None:
            raise _error("listing_fingerprint_conflict", "交付材料指纹已被其他条目占用")
        cur.execute(
            f"""
            UPDATE {_table('sales_items')}
            SET shop_id=%s, product_id=%s, fingerprint=%s, delivery_ciphertext=%s,
                listing_binding=CASE WHEN listing_binding='{{}}'::jsonb THEN %s::jsonb ELSE listing_binding END,
                sync_status='pending', error_code='', error_message='', updated_at=now()
            WHERE id=%s
            """,
            (
                shop_id, product_id, effective_fingerprint, effective_ciphertext,
                json.dumps(binding or {}, ensure_ascii=False), item_id,
            ),
        )
        _insert_event(cur, item_id, "freeze_listing", {"shop_id": shop_id, "product_id": product_id})
        return _get_item_with_cursor(cur, item_id, private=False)


def reconcile_inventory_target(
    item_id: int,
    *,
    expected_product_id: int,
    expected_inventory_id: str,
    expected_fingerprint: str,
    product_id: int,
    external_inventory_id: str,
    binding: dict,
    conn=None,
) -> dict:
    """校正同店铺库存归属；调用方须先核验远端撤回、目标材料及无订单事实。"""
    for field, value in (
        ("expected_inventory_id", expected_inventory_id),
        ("expected_fingerprint", expected_fingerprint),
        ("external_inventory_id", external_inventory_id),
    ):
        if not isinstance(value, str) or not value.strip():
            raise _error("invalid_field", f"{field} 必须是非空字符串")
    with _tx(conn) as tx, tx.cursor() as cur:
        current = _get_item_with_cursor(cur, item_id, private=True, for_update=True)
        if current is None:
            raise _error("item_not_found", f"条目不存在: {item_id}", 404)
        require_unreleased(current)
        require_unsold(current)
        if current["status"] != "listed" or current["sync_status"] != "idle":
            raise _error("listing_intent_active", "仅能校正已上架且同步空闲的条目", 409)
        if current["fingerprint"] != expected_fingerprint:
            raise _error("listing_intent_changed", "交付材料指纹与维护快照不一致", 409)
        cur.execute(
            f"""SELECT s.external_shop_id, p.external_product_id, p.goods_key
            FROM {_table('sales_products')} p
            JOIN {_table('sales_shops')} s ON s.id=p.shop_id
            WHERE p.id=%s AND p.shop_id=%s FOR SHARE OF s, p""",
            (product_id, current["shop_id"]),
        )
        target = cur.fetchone()
        if target is None:
            raise _error("product_shop_mismatch", "目标商品不属于原店铺", 409)
        target_binding = {field: str(target[field] or "") for field in (
            "external_shop_id", "external_product_id", "goods_key",
        )}
        if not isinstance(binding, dict) or binding != target_binding or not all(target_binding.values()):
            raise _error("listing_target_changed", "目标商品或商户标识与维护快照不一致", 409)
        if (current["product_id"] == product_id
                and current["external_inventory_id"] == external_inventory_id
                and current["listing_binding"] == target_binding):
            return _public_row(current)
        if (current["product_id"] != expected_product_id
                or current["external_inventory_id"] != expected_inventory_id):
            raise _error("listing_intent_changed", "原商品或库存编号与维护快照不一致", 409)
        records.advisory_xact_lock(tx, f"sales-inventory:{current['shop_id']}:{external_inventory_id}")
        cur.execute(
            f"""SELECT id FROM {_table('sales_items')}
            WHERE shop_id=%s AND external_inventory_id=%s AND id<>%s FOR UPDATE""",
            (current["shop_id"], external_inventory_id, item_id),
        )
        if cur.fetchone() is not None:
            raise _error("external_inventory_conflict", "目标外部库存已映射到其他条目", 409)
        cur.execute(
            f"""UPDATE {_table('sales_items')}
            SET product_id=%s, external_inventory_id=%s, listing_binding=%s::jsonb,
                error_code='', error_message='', updated_at=now()
            WHERE id=%s""",
            (product_id, external_inventory_id, json.dumps(target_binding, ensure_ascii=False), item_id),
        )
        _insert_event(cur, item_id, "inventory_target_reconciled", {
            "from_product_id": current["product_id"],
            "from_external_inventory_id": current["external_inventory_id"],
            "to_product_id": product_id,
            "to_external_inventory_id": external_inventory_id,
        })
        return _get_item_with_cursor(cur, item_id, private=False)


def confirm_inventory(item_id: int, *, shop_id: int, product_id: int,
                      external_inventory_id: str, sold: bool = False, order_ref: str = "",
                      order_amount: Any = None, currency: str = "CNY",
                      paid_at: Any = None, archive: bool = True, conn=None) -> dict:
    _validate_bool("sold", sold)
    _validate_bool("archive", archive)
    external_inventory_id = str(external_inventory_id or "").strip()
    # 订单回执可能只带订单号和卡片材料，库存接口没有逐行 ID 时允许空值；
    # 非空值仍受店铺范围唯一约束。
    with _tx(conn) as tx, tx.cursor() as cur:
        row = _get_item_with_cursor(cur, item_id, private=True, for_update=True)
        if row is None:
            raise _error("item_not_found", f"条目不存在: {item_id}", 404)
        require_unreleased(row)
        if row["shop_id"] != shop_id or row["product_id"] != product_id:
            raise _error("listing_target_immutable", "确认目标与冻结目标不一致")
        if row["status"] == "sold" and not sold:
            sold = True
        current_inventory_id = str(row.get("external_inventory_id") or "")
        if current_inventory_id and external_inventory_id and current_inventory_id != external_inventory_id:
            raise _error("external_inventory_conflict", "条目已有不同的外部库存映射")
        effective_inventory_id = external_inventory_id or current_inventory_id
        current_order_ref = str(row.get("order_ref") or "")
        if current_order_ref and order_ref and current_order_ref != str(order_ref):
            raise _error("order_ref_conflict", "条目已有不同的订单号")
        effective_order_ref = current_order_ref or str(order_ref or "")
        effective_order_amount = (
            row.get("order_amount") if row.get("order_amount") is not None else order_amount
        )
        effective_paid_at = row.get("paid_at") or paid_at
        effective_currency = str(row.get("currency") or currency or "CNY")
        if effective_inventory_id:
            records.advisory_xact_lock(
                tx, f"sales-inventory:{shop_id}:{effective_inventory_id}"
            )
        cur.execute(
            f"""
            SELECT id FROM {_table('sales_items')}
            WHERE shop_id=%s AND external_inventory_id=%s AND external_inventory_id <> '' AND id<>%s
            FOR UPDATE
            """,
            (shop_id, effective_inventory_id, item_id),
        )
        if cur.fetchone() is not None:
            raise _error("external_inventory_conflict", "外部库存已映射到其他条目")
        now = _now()
        new_status = "sold" if sold else ("sold" if row["status"] == "sold" else "listed")
        sold_at = row["sold_at"] or (now if sold else None)
        listed_at = row["listed_at"] or now
        archive_pending = bool(row["archive_pending"])
        cur.execute(
            f"""
            UPDATE {_table('sales_items')}
            SET status=%s, external_inventory_id=%s, order_ref=%s, order_amount=%s,
                currency=%s, paid_at=COALESCE(%s, paid_at),
                sold_at=%s, listed_at=%s, archive_pending=%s, sync_status='idle',
                error_code='', error_message='', updated_at=now()
            WHERE id=%s
            """,
            (
                new_status, effective_inventory_id, effective_order_ref, effective_order_amount,
                effective_currency, effective_paid_at, sold_at, listed_at, archive_pending, item_id,
            ),
        )
        _insert_event(cur, item_id, "confirm_inventory", {
            "external_inventory_id": external_inventory_id, "sold": sold, "archive": False,
        })
        return _get_item_with_cursor(cur, item_id, private=False)
