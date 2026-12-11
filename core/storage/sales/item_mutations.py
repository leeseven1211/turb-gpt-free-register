"""销售条目的加入、字段更新与释放。"""
from __future__ import annotations

from core.sales.errors import _error
from core.sales.item_policy import require_unreleased, require_unsold
from core.storage import records
from core.storage.sales.db import _table, _tx, _validate_bool
from core.storage.sales.events import _insert_event
from core.storage.sales.item_reads import _get_item_with_cursor, _public_row


_ITEM_FIELDS = {
    "status", "shop_id", "product_id", "external_inventory_id", "order_ref",
    "order_amount", "currency", "channel", "price", "sold_at", "paid_at", "note",
    "archived", "archive_pending", "sync_status", "error_code", "error_message",
    "order_status", "archive_owner_id",
}


def add_item(*, source_id: str, account_id: int, email: str, plan: str = "",
             note: str = "", restore_released: bool = False, conn=None) -> dict:
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(f"SELECT 1 FROM {_table('sales_sources')} WHERE id=%s", (source_id,))
        if cur.fetchone() is None:
            raise _error("source_not_found", f"来源不存在: {source_id}", 404)
        records.advisory_xact_lock(tx, f"sales-item-identity:{source_id}:{int(account_id)}")
        cur.execute(
            f"""
            INSERT INTO {_table('sales_items')}
                (source_id, account_id, email, plan, note, updated_at)
            VALUES (%s, %s, %s, %s, %s, now())
            ON CONFLICT (source_id, account_id) DO NOTHING
            RETURNING id
            """,
            (source_id, int(account_id), str(email), str(plan), str(note)),
        )
        inserted = cur.fetchone()
        if inserted:
            item_id = inserted["id"]
        else:
            cur.execute(
                f"""
                SELECT id, status, sync_status, shop_id, product_id, fingerprint,
                    delivery_ciphertext, external_inventory_id, listing_binding,
                    order_ref, order_amount, paid_at, order_status, sold_at, listed_at
                FROM {_table('sales_items')}
                WHERE source_id=%s AND account_id=%s
                FOR UPDATE
                """,
                (source_id, int(account_id)),
            )
            existing = cur.fetchone()
            item_id = existing["id"]
            if restore_released and existing["sync_status"] == "released":
                # 只有显式加入才能恢复纯待售条目，历史同步继续保留释放保护。
                cur.execute(
                    f"SELECT EXISTS(SELECT 1 FROM {_table('sales_item_events')} WHERE item_id=%s AND ("
                    "event IN ('freeze_listing', 'confirm_inventory', 'inventory_target_reconciled', 'order_status') "
                    "OR changes->>'status' IN ('listed', 'sold') "
                    "OR NULLIF(changes->>'shop_id', '') IS NOT NULL "
                    "OR NULLIF(changes->>'product_id', '') IS NOT NULL "
                    "OR NULLIF(changes->>'external_inventory_id', '') IS NOT NULL "
                    "OR NULLIF(changes->>'order_ref', '') IS NOT NULL "
                    "OR changes->>'order_amount' IS NOT NULL)) AS has_history",
                    (item_id,),
                )
                has_history = cur.fetchone()["has_history"]
                if has_history or existing["status"] != "for_sale" or existing["order_amount"] is not None or any(
                    existing[field] for field in (
                        "shop_id", "product_id", "fingerprint", "delivery_ciphertext",
                        "external_inventory_id", "listing_binding", "order_ref",
                        "paid_at", "order_status", "sold_at", "listed_at",
                    )
                ):
                    raise _error(
                        "sales_readd_requires_reconciliation",
                        "该条目保留历史上架、库存或订单记录，需先核对销售历史后再加入贩卖区",
                        409,
                    )
                cur.execute(
                    f"UPDATE {_table('sales_items')} SET sync_status='idle', "
                    "error_code='', error_message='', updated_at=now() WHERE id=%s",
                    (item_id,),
                )
                _insert_event(cur, item_id, "readded", {
                    "sync_status": "idle", "reason": "主动重新加入贩卖区",
                })
            if (
                existing["status"] == "for_sale"
                and not existing["shop_id"]
                and not existing["product_id"]
                and not existing["fingerprint"]
                and not existing["delivery_ciphertext"]
            ):
                cur.execute(
                    f"""
                    UPDATE {_table('sales_items')}
                    SET email=%s, plan=%s, note=%s, updated_at=now()
                    WHERE id=%s
                    """,
                    (str(email), str(plan), str(note), item_id),
                )
        return _get_item_with_cursor(cur, item_id, private=False)


def release_item(item_id: int, *, archived: bool, conn=None) -> dict:
    """在业务层确认远端库存已撤回后软释放，保留指纹与变更历史。"""
    _validate_bool("archived", archived)
    with _tx(conn) as tx, tx.cursor() as cur:
        current = _get_item_with_cursor(cur, item_id, private=True, for_update=True)
        if current is None:
            raise _error("item_not_found", "销售条目不存在", 404)
        if current["sync_status"] == "released":
            return _public_row(current)
        require_unsold(current)
        cur.execute(
            f"""UPDATE {_table('sales_items')}
            SET status='for_sale', shop_id=NULL, product_id=NULL, external_inventory_id='',
                listing_binding='{{}}'::jsonb, delivery_ciphertext=NULL, sync_status='released',
                archived=%s, archive_pending=FALSE, archive_owner_id='',
                error_code='', error_message='', updated_at=now()
            WHERE id=%s""", (archived, item_id),
        )
        _insert_event(cur, item_id, "released", {
            "shop_id": current["shop_id"], "product_id": current["product_id"],
            "external_inventory_id": current["external_inventory_id"], "archived": archived,
            "listing_binding": current["listing_binding"],
        })
        return _get_item_with_cursor(cur, item_id, private=False)


def patch_item(item_id: int, changes: dict, *, event: str = "", conn=None) -> dict:
    if not isinstance(changes, dict):
        raise _error("invalid_field", "条目变更必须是对象")
    unknown = set(changes) - _ITEM_FIELDS
    if unknown:
        raise _error("invalid_field", f"不支持的条目字段: {sorted(unknown)[0]}")
    with _tx(conn) as tx, tx.cursor() as cur:
        current = _get_item_with_cursor(cur, item_id, private=True, for_update=True)
        if current is None:
            raise _error("item_not_found", f"条目不存在: {item_id}", 404)
        if set(changes) - {"archive_pending", "archive_owner_id"}:
            require_unreleased(current)
        if current["status"] == "sold" and changes.get("status") not in (None, "sold"):
            has_external_evidence = any(
                current.get(field)
                for field in ("external_inventory_id", "order_ref", "order_amount", "paid_at", "order_status")
            )
            if has_external_evidence:
                raise _error("sold_status_immutable", "已有外部销售事实的条目不能降级")
            changes = {**changes, "sold_at": None}
        if current.get("fingerprint"):
            if "shop_id" in changes and changes["shop_id"] != current["shop_id"]:
                raise _error("listing_target_immutable", "已冻结条目不能改派店铺")
            if "product_id" in changes and changes["product_id"] != current["product_id"]:
                raise _error("listing_target_immutable", "已冻结条目不能改派商品")
            if (
                "external_inventory_id" in changes
                and changes["external_inventory_id"] != current["external_inventory_id"]
            ):
                raise _error("external_inventory_immutable", "已有外部库存映射不能改写")
        if "status" in changes and changes["status"] not in {"for_sale", "listed", "sold"}:
            raise _error("invalid_status", f"未知销售状态: {changes['status']}")
        if "archived" in changes:
            _validate_bool("archived", changes["archived"])
        if "archive_pending" in changes:
            _validate_bool("archive_pending", changes["archive_pending"])
        if not changes:
            return _public_row(current)
        sets = [f"{key}=%s" for key in changes]
        params = list(changes.values())
        sets.append("updated_at=now()")
        params.append(item_id)
        cur.execute(f"UPDATE {_table('sales_items')} SET {', '.join(sets)} WHERE id=%s", params)
        _insert_event(cur, item_id, event, changes)
        return _get_item_with_cursor(cur, item_id, private=False)
