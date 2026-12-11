"""店铺商品目录及已绑定商品查询。"""
from __future__ import annotations

from typing import Any

from core.sales.errors import _error
from core.storage.sales.db import _json_value, _table, _tx


def _public_product(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _json_value(row.get(key)) for key in (
        "id", "shop_id", "external_product_id", "goods_key", "name", "status", "price",
        "created_at", "updated_at",
    )}


def replace_products(shop_id: int, products: list[dict], *, conn=None) -> list[dict]:
    if not isinstance(products, list):
        raise _error("invalid_field", "商品必须是列表")
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(f"SELECT 1 FROM {_table('sales_shops')} WHERE id=%s", (shop_id,))
        if cur.fetchone() is None:
            raise _error("shop_not_found", f"店铺不存在: {shop_id}", 404)
        external_ids = []
        for data in products:
            external_id = str(data.get("external_product_id") or "").strip()
            if not external_id:
                raise _error("invalid_field", "商品 external_product_id 不能为空")
            external_ids.append(external_id)
            cur.execute(
                f"""
                INSERT INTO {_table('sales_products')}
                    (shop_id, external_product_id, goods_key, name, status, price, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, now())
                ON CONFLICT (shop_id, external_product_id) DO UPDATE SET
                    goods_key=EXCLUDED.goods_key, name=EXCLUDED.name, status=EXCLUDED.status,
                    price=EXCLUDED.price, updated_at=now()
                """,
                (
                    shop_id, external_id, str(data.get("goods_key") or ""),
                    str(data.get("name") or ""), str(data.get("status") or "active"),
                    data.get("price"),
                ),
            )
        if external_ids:
            cur.execute(
                f"""
                UPDATE {_table('sales_products')}
                SET status='unavailable', updated_at=now()
                WHERE shop_id=%s AND external_product_id <> ALL(%s)
                """,
                (shop_id, external_ids),
            )
        else:
            cur.execute(
                f"UPDATE {_table('sales_products')} SET status='unavailable', updated_at=now() WHERE shop_id=%s",
                (shop_id,),
            )
        cur.execute(f"SELECT * FROM {_table('sales_products')} WHERE shop_id=%s ORDER BY id", (shop_id,))
        return [_public_product(row) for row in cur.fetchall()]


def list_products(shop_id: int, *, conn=None) -> list[dict]:
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('sales_products')} WHERE shop_id=%s ORDER BY id", (shop_id,))
        return [_public_product(row) for row in cur.fetchall()]


def get_product(product_id: int, *, conn=None) -> dict | None:
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('sales_products')} WHERE id=%s", (product_id,))
        row = cur.fetchone()
        return _public_product(row) if row else None


def bound_product_ids(shop_id: int, *, conn=None) -> set[int]:
    """读取本店已有销售条目关联的商品，不依赖当前回读的库存编号。"""
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(
            f"SELECT DISTINCT product_id FROM {_table('sales_items')} "
            "WHERE shop_id=%s AND product_id IS NOT NULL",
            (shop_id,),
        )
        return {row["product_id"] for row in cur.fetchall()}
