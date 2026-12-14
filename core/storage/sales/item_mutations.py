"""销售条目的加入、字段更新与释放。"""
from __future__ import annotations

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.domain_entities import SalesEvent, SalesItem, SalesSource
from core.storage.orm.session import orm_session

from core.sales.errors import _error
from core.sales.item_policy import require_unreleased, require_unsold
from core.storage import records
from core.storage.sales.db import _tx, _validate_bool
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
        with orm_session(tx) as session:
            source = session.scalar(select(SalesSource.id).where(SalesSource.id == source_id))
        if source is None:
            raise _error("source_not_found", f"来源不存在: {source_id}", 404)
        records.advisory_xact_lock(tx, f"sales-item-identity:{source_id}:{int(account_id)}")
        with orm_session(tx) as session:
            inserted = session.execute(insert(SalesItem).values(
                source_id=source_id, account_id=int(account_id), email=str(email), plan=str(plan),
                note=str(note), updated_at=func.now(),
            ).on_conflict_do_nothing(index_elements=[SalesItem.source_id, SalesItem.account_id]).returning(SalesItem.id)).mappings().first()
        if inserted:
            item_id = inserted["id"]
        else:
            fields = ("id", "status", "sync_status", "shop_id", "product_id", "fingerprint",
                      "delivery_ciphertext", "external_inventory_id", "listing_binding", "order_ref", "order_amount",
                      "paid_at", "order_status", "sold_at", "listed_at")
            with orm_session(tx) as session:
                existing = session.execute(select(*(getattr(SalesItem, name) for name in fields)).where(
                    SalesItem.source_id == source_id, SalesItem.account_id == int(account_id)).with_for_update()).mappings().one()
            item_id = existing["id"]
            if restore_released and existing["sync_status"] == "released":
                # 只有显式加入才能恢复纯待售条目，历史同步继续保留释放保护。
                history = ("shop_id", "product_id", "external_inventory_id", "order_ref")
                with orm_session(tx) as session:
                    has_history = bool(session.scalar(select(select(SalesEvent.id).where(
                        SalesEvent.item_id == item_id,
                        or_(SalesEvent.event.in_(("freeze_listing", "confirm_inventory", "inventory_target_reconciled", "order_status")),
                            SalesEvent.changes["status"].astext.in_(("listed", "sold")),
                            *(func.nullif(SalesEvent.changes[field].astext, "").is_not(None) for field in history),
                            SalesEvent.changes["order_amount"].astext.is_not(None)),
                    ).exists())))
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
                with orm_session(tx) as session:
                    session.execute(update(SalesItem).where(SalesItem.id == item_id).values(
                        sync_status="idle", error_code="", error_message="", updated_at=func.now()))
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
                with orm_session(tx) as session:
                    session.execute(update(SalesItem).where(SalesItem.id == item_id).values(
                        email=str(email), plan=str(plan), note=str(note), updated_at=func.now()))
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
        with orm_session(tx) as session:
            session.execute(update(SalesItem).where(SalesItem.id == item_id).values(
                status="for_sale", shop_id=None, product_id=None, external_inventory_id="",
                listing_binding={}, delivery_ciphertext=None, sync_status="released", archived=archived,
                archive_pending=False, archive_owner_id="", error_code="", error_message="", updated_at=func.now()))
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
        with orm_session(tx) as session:
            session.execute(update(SalesItem).where(SalesItem.id == item_id).values(**changes, updated_at=func.now()))
        _insert_event(cur, item_id, event, changes)
        return _get_item_with_cursor(cur, item_id, private=False)
