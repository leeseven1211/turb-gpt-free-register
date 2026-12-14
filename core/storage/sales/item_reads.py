"""销售条目的分页、内部映射与待处理库存读模型。"""
from __future__ import annotations

from typing import Any

from sqlalchemy import and_, any_, func, or_, select

from core.sales.errors import _error
from core.storage import records
from core.storage.orm.domain_entities import SalesItem, SalesProduct, SalesShop
from core.storage.orm.session import orm_session
from core.storage.sales.db import _json_value, _tx, init

_PUBLIC_ITEM_FIELDS = (
    "id", "source_id", "account_id", "email", "plan", "status", "shop_id",
    "product_id", "shop_name", "product_name", "external_inventory_id", "order_ref",
    "order_amount", "currency", "channel", "price", "product_price", "sold_at", "paid_at", "note",
    "listed_at", "archived", "archive_pending", "sync_status", "error_code",
    "error_message", "order_status", "created_at", "updated_at",
)


def _public_row(row: dict[str, Any], *, private: bool = False) -> dict[str, Any]:
    result = {field: _json_value(row.get(field)) for field in _PUBLIC_ITEM_FIELDS}
    if private:
        result["fingerprint"] = row.get("fingerprint")
        result["delivery_ciphertext"] = row.get("delivery_ciphertext")
        result["archive_owner_id"] = row.get("archive_owner_id")
        result["listing_binding"] = row.get("listing_binding") or {}
    return result


def _join(statement):
    return statement.select_from(SalesItem).outerjoin(SalesShop, SalesShop.id == SalesItem.shop_id).outerjoin(
        SalesProduct, SalesProduct.id == SalesItem.product_id)


def _item_select(*, private=False):
    # 公共读取保留原有窄投影，避免读取交付密文和指纹。
    excluded = set() if private else {"fingerprint", "delivery_ciphertext"}
    columns = [getattr(SalesItem, column.key) for column in SalesItem.__table__.columns
               if column.key not in excluded]
    return _join(select(*columns, SalesShop.name.label("shop_name"),
                        SalesProduct.name.label("product_name"), SalesProduct.price.label("product_price")))


def _rows(session, statement, *, private=False):
    return [_public_row(dict(row), private=private) for row in session.execute(statement).mappings()]


def _get_item_with_cursor(cur, item_id: int, *, private: bool = False, for_update: bool = False):
    statement = _item_select(private=private).where(SalesItem.id == item_id)
    if for_update:
        statement = statement.with_for_update(of=SalesItem)
    with orm_session(cur.connection) as session:
        rows = _rows(session, statement, private=private)
        return rows[0] if rows else None


def get_item(item_id: int, *, private: bool = False, conn=None, for_update: bool = False) -> dict | None:
    with _tx(conn) as tx, tx.cursor() as cur:
        return _get_item_with_cursor(cur, item_id, private=private, for_update=for_update)


def get_items(item_ids: list[int], *, private: bool = False, conn=None) -> list[dict]:
    if not item_ids:
        return []
    with _tx(conn) as tx, orm_session(tx) as session:
        return _rows(session, _item_select(private=private).where(
            SalesItem.id == any_(item_ids)).order_by(SalesItem.id), private=private)


def list_items(*, page: int = 1, page_size: int = 20, status: str = "",
               shop_id: int | None = None, source_id: str = "", q: str = "") -> dict:
    init()
    page = max(1, int(page))
    page_size = min(200, max(1, int(page_size)))
    conditions = [SalesItem.sync_status != "released"]
    if shop_id is not None:
        conditions.append(SalesItem.shop_id == int(shop_id))
    if source_id:
        conditions.append(SalesItem.source_id == source_id)
    if q:
        pattern = f"%{q}%"
        conditions.append(or_(SalesItem.email.ilike(pattern), SalesItem.source_id.ilike(pattern),
                              SalesItem.order_ref.ilike(pattern), func.coalesce(SalesShop.name, "").ilike(pattern),
                              func.coalesce(SalesProduct.name, "").ilike(pattern)))
    scoped = list(conditions)
    if status:
        if status not in {"for_sale", "listed", "sold"}:
            raise _error("invalid_status", f"未知销售状态: {status}")
        scoped.append(SalesItem.status == status)
    with records.transaction() as conn, orm_session(conn) as session:
        total = int(session.scalar(_join(select(func.count())).where(*scoped)))
        counts = {"all": 0, "for_sale": 0, "listed": 0, "sold": 0}
        for state, count in session.execute(_join(select(SalesItem.status, func.count())).where(
                *conditions).group_by(SalesItem.status)):
            counts[state] = int(count)
            counts["all"] += int(count)
        items = _rows(session, _item_select().where(*scoped).order_by(SalesItem.id.desc()).limit(
            page_size).offset((page - 1) * page_size))
    return {"items": items, "total": total, "page": page, "page_size": page_size, "counts": counts}


def list_archive_pending(*, limit: int = 100, owner_id: str | None = None) -> list[dict]:
    init()
    limit = max(1, min(1000, int(limit)))
    statement = _item_select().where(SalesItem.archive_pending.is_(True))
    if owner_id:
        statement = statement.where(or_(
            and_(SalesItem.shop_id.is_(None), SalesItem.archive_owner_id == owner_id),
            and_(SalesItem.shop_id.is_not(None), SalesShop.owner_id == owner_id)))
    with records.transaction() as conn, orm_session(conn) as session:
        return _rows(session, statement.order_by(SalesItem.updated_at, SalesItem.id).limit(limit))


def list_listing_pending(*, limit: int = 100, owner_id: str | None = None) -> list[dict]:
    init()
    limit = max(1, min(1000, int(limit)))
    statement = _item_select(private=True).where(
        SalesItem.sync_status == "pending", SalesItem.shop_id.is_not(None), SalesItem.product_id.is_not(None),
        SalesShop.archived_at.is_(None), func.nullif(SalesItem.fingerprint, "").is_not(None),
        func.nullif(SalesItem.delivery_ciphertext, "").is_not(None), SalesItem.status != "sold",
    )
    if owner_id:
        statement = statement.where(SalesShop.owner_id == owner_id)
    with records.transaction() as conn, orm_session(conn) as session:
        return _rows(session, statement.order_by(SalesItem.updated_at, SalesItem.id).limit(limit), private=True)


def find_inventory_items(shop_id: int, *, inventory_ids: list[str] | None = None,
                         fingerprints: list[str] | None = None, order_refs: list[str] | None = None,
                         conn=None) -> list[dict]:
    """按外部回读材料批量查找条目，结果包含内部匹配所需私有字段。"""
    inventory_ids = [str(value) for value in (inventory_ids or []) if str(value)]
    fingerprints = [str(value) for value in (fingerprints or []) if str(value)]
    order_refs = [str(value) for value in (order_refs or []) if str(value)]
    if not inventory_ids and not fingerprints and not order_refs:
        return []
    conditions = []
    if inventory_ids:
        conditions.append(and_(SalesItem.shop_id == shop_id, SalesItem.external_inventory_id == any_(inventory_ids)))
    if order_refs:
        conditions.append(and_(SalesItem.shop_id == shop_id, SalesItem.order_ref == any_(order_refs)))
    if fingerprints:
        conditions.append(SalesItem.fingerprint == any_(fingerprints))
    with _tx(conn) as tx, orm_session(tx) as session:
        return _rows(session, _item_select(private=True).where(or_(*conditions)).order_by(SalesItem.id), private=True)
