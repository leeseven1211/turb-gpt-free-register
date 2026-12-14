"""销售店铺资料及历史归档。"""
from __future__ import annotations

from typing import Any

from core.sales.errors import _error
from sqlalchemy import delete, exists, func, insert, select, update

from core.storage import records
from core.storage.orm.session import orm_session
from core.storage.orm.domain_entities import SalesItem, SalesShop, entity_dict
from core.storage.sales.db import _json_value, _tx, _validate_bool, init


_SHOP_FIELDS = {
    "name", "platform", "base_url", "token_env", "external_shop_id", "enabled",
    "owner_id", "sync_interval", "last_synced_at", "error_code", "error_message",
}


def _public_shop(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _json_value(row.get(key)) for key in (
        "id", "name", "platform", "base_url", "token_env", "external_shop_id",
        "enabled", "owner_id", "sync_interval", "last_synced_at", "error_code",
        "error_message", "archived_at", "created_at", "updated_at",
    )}


def list_shops() -> list[dict]:
    init()
    with records.transaction() as conn, orm_session(conn) as session:
        return [_public_shop(entity_dict(row)) for row in session.scalars(
            select(SalesShop).where(SalesShop.archived_at.is_(None)).order_by(SalesShop.id))]


def delete_shop(shop_id: int, *, conn=None) -> dict:
    """删除没有销售历史的店铺，保留有历史条目的店铺作为归档快照。"""
    with _tx(conn) as tx, orm_session(tx) as session:
        shop = session.execute(select(SalesShop.archived_at).where(SalesShop.id == shop_id).with_for_update()).first()
        if shop is None:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}", 404)
        if shop.archived_at is not None:
            return {"shop_id": shop_id, "deleted": False, "archived": True}
        if session.scalar(select(exists().where(SalesItem.shop_id == shop_id))):
            session.execute(update(SalesShop).where(SalesShop.id == shop_id).values(
                archived_at=func.coalesce(SalesShop.archived_at, func.now()), enabled=False, updated_at=func.now()))
            return {"shop_id": shop_id, "deleted": False, "archived": True}
        session.execute(delete(SalesShop).where(SalesShop.id == shop_id))
        return {"shop_id": shop_id, "deleted": True, "archived": False}


def save_shop(data: dict, *, conn=None) -> dict:
    if not isinstance(data, dict):
        raise _error("invalid_field", "店铺数据必须是对象")
    enabled = data.get("enabled", False)
    _validate_bool("enabled", enabled)
    values = {
        "name": str(data.get("name") or ""),
        "platform": str(data.get("platform") or "liandong"),
        "base_url": str(data.get("base_url") or "https://wzyp.cn"),
        "token_env": str(data.get("token_env") or ""),
        "external_shop_id": str(data.get("external_shop_id") or ""),
        "enabled": enabled,
        "owner_id": str(data.get("owner_id") or "local"),
        "sync_interval": int(data.get("sync_interval", 60)),
    }
    if not values["name"]:
        raise _error("invalid_field", "店铺 name 不能为空")
    if values["sync_interval"] <= 0:
        raise _error("invalid_field", "sync_interval 必须大于 0")
    unknown = set(data) - (_SHOP_FIELDS | {"id"})
    if unknown:
        raise _error("invalid_field", f"不支持的店铺字段: {sorted(unknown)[0]}")
    with _tx(conn) as tx, orm_session(tx) as session:
        shop_id = data.get("id")
        statement = insert(SalesShop).values(**values) if shop_id is None else (
            update(SalesShop).where(SalesShop.id == int(shop_id)).values(**values, updated_at=func.now()))
        row = session.scalars(statement.returning(SalesShop)).first()
        if row is None:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}")
        return _public_shop(entity_dict(row))


def get_shop(shop_id: int, *, conn=None) -> dict | None:
    with _tx(conn) as tx, orm_session(tx) as session:
        row = session.scalars(select(SalesShop).where(SalesShop.id == shop_id)).first()
        return _public_shop(entity_dict(row)) if row else None


def patch_shop(shop_id: int, changes: dict, *, conn=None) -> dict:
    if not isinstance(changes, dict):
        raise _error("invalid_field", "店铺变更必须是对象")
    unknown = set(changes) - _SHOP_FIELDS
    if unknown:
        raise _error("invalid_field", f"不支持的店铺字段: {sorted(unknown)[0]}")
    if "enabled" in changes:
        _validate_bool("enabled", changes["enabled"])
    if not changes:
        row = get_shop(shop_id)
        if row is None:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}", 404)
        return row
    values = dict(changes)
    if "sync_interval" in values:
        values["sync_interval"] = int(values["sync_interval"])
        if values["sync_interval"] <= 0:
            raise _error("invalid_field", "sync_interval 必须大于 0")
    with _tx(conn) as tx, orm_session(tx) as session:
        row = session.scalars(update(SalesShop).where(SalesShop.id == shop_id).values(
            **values, updated_at=func.now()).returning(SalesShop)).first()
        if row is None:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}", 404)
        return _public_shop(entity_dict(row))
