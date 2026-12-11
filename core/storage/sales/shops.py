"""销售店铺资料及历史归档。"""
from __future__ import annotations

from typing import Any

from core.sales.errors import _error
from core.storage import records
from core.storage.sales.db import _json_value, _table, _tx, _validate_bool, init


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
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('sales_shops')} WHERE archived_at IS NULL ORDER BY id")
        return [_public_shop(row) for row in cur.fetchall()]


def delete_shop(shop_id: int, *, conn=None) -> dict:
    """删除没有销售历史的店铺，保留有历史条目的店铺作为归档快照。"""
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(
            f"SELECT archived_at FROM {_table('sales_shops')} WHERE id=%s FOR UPDATE",
            (shop_id,),
        )
        shop = cur.fetchone()
        if shop is None:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}", 404)
        if shop["archived_at"] is not None:
            return {"shop_id": shop_id, "deleted": False, "archived": True}
        cur.execute(
            f"SELECT EXISTS("
            f"SELECT 1 FROM {_table('sales_items')} WHERE shop_id=%s"
            f") AS has_history",
            (shop_id,),
        )
        if cur.fetchone()["has_history"]:
            cur.execute(
                f"""
                UPDATE {_table('sales_shops')}
                SET archived_at=COALESCE(archived_at, now()), enabled=FALSE, updated_at=now()
                WHERE id=%s
                """,
                (shop_id,),
            )
            return {"shop_id": shop_id, "deleted": False, "archived": True}
        cur.execute(f"DELETE FROM {_table('sales_shops')} WHERE id=%s", (shop_id,))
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
    with _tx(conn) as tx, tx.cursor() as cur:
        shop_id = data.get("id")
        if shop_id is None:
            cur.execute(
                f"""
                INSERT INTO {_table('sales_shops')}
                    (name, platform, base_url, token_env, external_shop_id, enabled,
                     owner_id, sync_interval)
                VALUES (%(name)s, %(platform)s, %(base_url)s, %(token_env)s, %(external_shop_id)s,
                        %(enabled)s, %(owner_id)s, %(sync_interval)s)
                RETURNING *
                """,
                values,
            )
        else:
            cur.execute(
                f"""
                UPDATE {_table('sales_shops')}
                SET name=%(name)s, platform=%(platform)s, base_url=%(base_url)s,
                    token_env=%(token_env)s, external_shop_id=%(external_shop_id)s,
                    enabled=%(enabled)s, owner_id=%(owner_id)s,
                    sync_interval=%(sync_interval)s, updated_at=now()
                WHERE id=%(id)s
                RETURNING *
                """,
                {**values, "id": int(shop_id)},
            )
        row = cur.fetchone()
        if not row:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}")
        return _public_shop(row)


def get_shop(shop_id: int, *, conn=None) -> dict | None:
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('sales_shops')} WHERE id=%s", (shop_id,))
        row = cur.fetchone()
        return _public_shop(row) if row else None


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
    with _tx(conn) as tx, tx.cursor() as cur:
        sets = []
        params: list[Any] = []
        for field, value in changes.items():
            if field == "sync_interval":
                value = int(value)
                if value <= 0:
                    raise _error("invalid_field", "sync_interval 必须大于 0")
            sets.append(f"{field}=%s")
            params.append(value)
        sets.append("updated_at=now()")
        params.append(shop_id)
        cur.execute(
            f"UPDATE {_table('sales_shops')} SET {', '.join(sets)} WHERE id=%s RETURNING *",
            params,
        )
        row = cur.fetchone()
        if not row:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}", 404)
        return _public_shop(row)
