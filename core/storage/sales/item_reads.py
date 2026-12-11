"""销售条目的分页、内部映射与待处理库存读模型。"""
from __future__ import annotations

from typing import Any

from core.sales.errors import _error
from core.storage import records
from core.storage.sales.db import _json_value, _table, _tx, init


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


def _item_sql(*, private: bool = True) -> str:
    columns = ", ".join(f"i.{field}" for field in (
        "id", "source_id", "account_id", "email", "plan", "status", "shop_id",
        "product_id", "external_inventory_id", "order_ref", "order_amount",
        "currency", "channel", "price", "sold_at", "paid_at", "note", "listed_at",
        "archived", "archive_pending", "sync_status", "error_code", "error_message",
        "created_at", "updated_at", "fingerprint", "delivery_ciphertext", "order_status",
        "archive_owner_id", "listing_binding",
    ))
    if not private:
        columns = ", ".join(
            f"i.{field}" for field in (
                "id", "source_id", "account_id", "email", "plan", "status", "shop_id",
                "product_id", "external_inventory_id", "order_ref", "order_amount",
                "currency", "channel", "price", "sold_at", "paid_at", "note", "listed_at",
                "archived", "archive_pending", "sync_status", "error_code",
                "error_message", "created_at", "updated_at", "order_status",
                "archive_owner_id", "listing_binding",
            )
        )
    return (
        f"SELECT {columns}, s.name AS shop_name, p.name AS product_name, "
        "p.price AS product_price "
        f"FROM {_table('sales_items')} i "
        f"LEFT JOIN {_table('sales_shops')} s ON s.id=i.shop_id "
        f"LEFT JOIN {_table('sales_products')} p ON p.id=i.product_id "
    )


def _get_item_with_cursor(cur, item_id: int, *, private: bool = False, for_update: bool = False):
    sql = _item_sql(private=private) + "WHERE i.id=%s"
    if for_update:
        sql += " FOR UPDATE OF i"
    cur.execute(sql, (item_id,))
    row = cur.fetchone()
    return _public_row(row, private=private) if row else None


def get_item(
    item_id: int,
    *,
    private: bool = False,
    conn=None,
    for_update: bool = False,
) -> dict | None:
    with _tx(conn) as tx, tx.cursor() as cur:
        return _get_item_with_cursor(cur, item_id, private=private, for_update=for_update)


def get_items(item_ids: list[int], *, private: bool = False, conn=None) -> list[dict]:
    if not item_ids:
        return []
    with _tx(conn) as tx, tx.cursor() as cur:
        sql = _item_sql(private=private) + "WHERE i.id = ANY(%s) ORDER BY i.id"
        cur.execute(sql, (item_ids,))
        return [_public_row(row, private=private) for row in cur.fetchall()]


def list_items(*, page: int = 1, page_size: int = 20, status: str = "",
               shop_id: int | None = None, source_id: str = "", q: str = "") -> dict:
    init()
    page = max(1, int(page))
    page_size = min(200, max(1, int(page_size)))
    clauses = ["i.sync_status <> 'released'"]
    params: list[Any] = []
    count_clauses = ["i.sync_status <> 'released'"]
    count_params: list[Any] = []
    if status:
        if status not in {"for_sale", "listed", "sold"}:
            raise _error("invalid_status", f"未知销售状态: {status}")
        clauses.append("i.status=%s")
        params.append(status)
    if shop_id is not None:
        clauses.append("i.shop_id=%s")
        params.append(int(shop_id))
        count_clauses.append("i.shop_id=%s")
        count_params.append(int(shop_id))
    if source_id:
        clauses.append("i.source_id=%s")
        params.append(source_id)
        count_clauses.append("i.source_id=%s")
        count_params.append(source_id)
    if q:
        clauses.append("(i.email ILIKE %s OR i.source_id ILIKE %s OR i.order_ref ILIKE %s OR COALESCE(s.name,'') ILIKE %s OR COALESCE(p.name,'') ILIKE %s)")
        pattern = f"%{q}%"
        params.extend([pattern] * 5)
        count_clauses.append(clauses[-1])
        count_params.extend([pattern] * 5)
    where = " AND ".join(clauses)
    count_where = " AND ".join(count_clauses)
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {_table('sales_items')} i LEFT JOIN {_table('sales_shops')} s ON s.id=i.shop_id LEFT JOIN {_table('sales_products')} p ON p.id=i.product_id WHERE {where}", params)
        total = int(cur.fetchone()["n"])
        cur.execute(
            f"SELECT i.status, count(*) AS n FROM {_table('sales_items')} i LEFT JOIN {_table('sales_shops')} s ON s.id=i.shop_id LEFT JOIN {_table('sales_products')} p ON p.id=i.product_id WHERE {count_where} GROUP BY i.status",
            count_params,
        )
        counts = {"all": 0, "for_sale": 0, "listed": 0, "sold": 0}
        for row in cur.fetchall():
            counts[row["status"]] = int(row["n"])
            counts["all"] += int(row["n"])
        offset = (page - 1) * page_size
        cur.execute(
            _item_sql(private=False) + f"WHERE {where} ORDER BY i.id DESC LIMIT %s OFFSET %s",
            [*params, page_size, offset],
        )
        items = [_public_row(row) for row in cur.fetchall()]
    return {"items": items, "total": total, "page": page, "page_size": page_size, "counts": counts}


def list_archive_pending(*, limit: int = 100, owner_id: str | None = None) -> list[dict]:
    init()
    limit = max(1, min(1000, int(limit)))
    with records.transaction() as conn, conn.cursor() as cur:
        owner_clause = ""
        params: list[Any] = [limit]
        if owner_id:
            owner_clause = (
                " AND ((i.shop_id IS NULL AND i.archive_owner_id=%s)"
                " OR (i.shop_id IS NOT NULL AND s.owner_id=%s))"
            )
            params[0:0] = [owner_id, owner_id]
        cur.execute(
            _item_sql(private=False)
            + f"WHERE i.archive_pending=TRUE{owner_clause} "
              "ORDER BY i.updated_at, i.id LIMIT %s",
            params,
        )
        return [_public_row(row) for row in cur.fetchall()]


def list_listing_pending(*, limit: int = 100, owner_id: str | None = None) -> list[dict]:
    init()
    limit = max(1, min(1000, int(limit)))
    with records.transaction() as conn, conn.cursor() as cur:
        owner_clause = ""
        params: list[Any] = [limit]
        if owner_id:
            owner_clause = "AND s.owner_id=%s"
            params.insert(0, owner_id)
        cur.execute(
            _item_sql(private=True)
            + f"""
            WHERE i.sync_status='pending'
              AND i.shop_id IS NOT NULL AND i.product_id IS NOT NULL
              AND s.archived_at IS NULL
              AND NULLIF(i.fingerprint, '') IS NOT NULL
              AND NULLIF(i.delivery_ciphertext, '') IS NOT NULL
              AND i.status <> 'sold'
              {owner_clause if owner_clause else 'AND TRUE'}
            ORDER BY i.updated_at, i.id LIMIT %s
            """,
            params,
        )
        return [_public_row(row, private=True) for row in cur.fetchall()]


def find_inventory_items(
    shop_id: int,
    *,
    inventory_ids: list[str] | None = None,
    fingerprints: list[str] | None = None,
    order_refs: list[str] | None = None,
    conn=None,
) -> list[dict]:
    """按外部回读材料批量查找条目，结果包含内部匹配所需私有字段。"""
    inventory_ids = [str(value) for value in (inventory_ids or []) if str(value)]
    fingerprints = [str(value) for value in (fingerprints or []) if str(value)]
    order_refs = [str(value) for value in (order_refs or []) if str(value)]
    if not inventory_ids and not fingerprints and not order_refs:
        return []
    with _tx(conn) as tx, tx.cursor() as cur:
        clauses: list[str] = []
        params: list[Any] = []
        if inventory_ids:
            clauses.append("(i.shop_id=%s AND i.external_inventory_id = ANY(%s))")
            params.extend([shop_id, inventory_ids])
        if order_refs:
            clauses.append("(i.shop_id=%s AND i.order_ref = ANY(%s))")
            params.extend([shop_id, order_refs])
        if fingerprints:
            clauses.append("i.fingerprint = ANY(%s)")
            params.append(fingerprints)
        cur.execute(
            _item_sql(private=True) + "WHERE " + " OR ".join(clauses) + " ORDER BY i.id",
            params,
        )
        return [_public_row(row, private=True) for row in cur.fetchall()]
