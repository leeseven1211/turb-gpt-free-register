"""店铺商品目录及已绑定商品查询。"""
from __future__ import annotations

from typing import Any

from sqlalchemy import all_, func, select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.session import orm_session
from core.storage.orm.domain_entities import SalesItem, SalesProduct, SalesShop, entity_dict

from core.sales.errors import _error
from core.storage.sales.db import _json_value, _tx


def _public_product(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _json_value(row.get(key)) for key in (
        "id", "shop_id", "external_product_id", "goods_key", "name", "status", "price",
        "created_at", "updated_at",
    )}


def replace_products(shop_id: int, products: list[dict], *, conn=None) -> list[dict]:
    if not isinstance(products, list):
        raise _error("invalid_field", "商品必须是列表")
    with _tx(conn) as tx, orm_session(tx) as session:
        if session.scalar(select(SalesShop.id).where(SalesShop.id == shop_id)) is None:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}", 404)
        external_ids = []
        for data in products:
            external_id = str(data.get("external_product_id") or "").strip()
            if not external_id:
                raise _error("invalid_field", "商品 external_product_id 不能为空")
            external_ids.append(external_id)
            statement = insert(SalesProduct).values(
                shop_id=shop_id, external_product_id=external_id,
                goods_key=str(data.get("goods_key") or ""), name=str(data.get("name") or ""),
                status=str(data.get("status") or "active"), price=data.get("price"), updated_at=func.now(),
            )
            session.execute(statement.on_conflict_do_update(
                index_elements=[SalesProduct.shop_id, SalesProduct.external_product_id],
                set_={name: getattr(statement.excluded, name)
                      for name in ("goods_key", "name", "status", "price", "updated_at")},
            ))
        condition = SalesProduct.shop_id == shop_id
        if external_ids:
            condition &= SalesProduct.external_product_id != all_(external_ids)
        session.execute(update(SalesProduct).where(condition).values(status="unavailable", updated_at=func.now()).execution_options(synchronize_session=False))
        return [_public_product(entity_dict(row)) for row in session.scalars(
            select(SalesProduct).where(SalesProduct.shop_id == shop_id).order_by(SalesProduct.id))]


def list_products(shop_id: int, *, conn=None) -> list[dict]:
    with _tx(conn) as tx, orm_session(tx) as session:
        return [_public_product(entity_dict(row)) for row in session.scalars(
            select(SalesProduct).where(SalesProduct.shop_id == shop_id).order_by(SalesProduct.id))]


def get_product(product_id: int, *, conn=None) -> dict | None:
    with _tx(conn) as tx, orm_session(tx) as session:
        row = session.scalars(select(SalesProduct).where(SalesProduct.id == product_id)).first()
        return _public_product(entity_dict(row)) if row else None


def bound_product_ids(shop_id: int, *, conn=None) -> set[int]:
    """读取本店已有销售条目关联的商品，不依赖当前回读的库存编号。"""
    with _tx(conn) as tx, orm_session(tx) as session:
        return set(session.scalars(select(SalesItem.product_id).distinct().where(
            SalesItem.shop_id == shop_id, SalesItem.product_id.is_not(None))))
