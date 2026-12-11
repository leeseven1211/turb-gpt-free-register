"""邮箱池分页和导入前的地址去重查询。"""
from __future__ import annotations

from typing import Any

from core.storage import records as record_store
from core.storage.query_support import PageRequest, _connect, _facet_dict, _q, _revision, _text


_POOL_SPECS = {
    "outlook": record_store.OUTLOOK_POOL,
    "generic_api": record_store.GENERIC_API_POOL,
    "cloudflare_domain": record_store.DOMAIN_POOL,
    "icloud_hide": record_store.ICLOUD_HIDE_POOL,
    "email_butler": record_store.EMAIL_BUTLER_POOL,
}


def _pool_union(source: str = "") -> str:
    if source and source in _POOL_SPECS:
        spec = _POOL_SPECS[source]
        return (
            f"SELECT '{source}'::text AS source, id, email, created_at, updated_at, status, used_at, "
            f"registered_account_id, data FROM {_q(spec)}"
        )
    parts = []
    for source_name, spec in _POOL_SPECS.items():
        parts.append(
            f"SELECT '{source_name}'::text AS source, id, email, created_at, updated_at, status, used_at, "
            f"registered_account_id, data FROM {_q(spec)}"
        )
    return " UNION ALL ".join(parts)


def email_pool_existing_emails(source: str, emails: list[str] | set[str]) -> set[str]:
    """Preview the same cross-source and historical conflicts as explicit import."""
    source_key = _text(source).lower()
    spec = _POOL_SPECS.get(source_key)
    if spec is None:
        raise ValueError("邮箱来源非法")
    normalized = sorted({str(email or "").strip().lower() for email in emails if str(email or "").strip()})
    if not normalized:
        return set()
    parts = [f"SELECT lower(email) AS email FROM {_q(table)}" for table in _POOL_SPECS.values()]
    parts += [f"SELECT lower(email) AS email FROM {_q(record_store.ACCOUNTS)}",
              f"SELECT address_norm AS email FROM {_q(record_store.EMAIL_ADDRESS_ALLOCATIONS)}",
              f"SELECT address_norm AS email FROM {_q(record_store.LOCAL_EMAIL_CLAIMS)}",
              f"SELECT lower(COALESCE(address_norm, data->'mailbox'->>'email', '')) AS email "
              f"FROM {_q(record_store.EMAIL_BUTLER_CLAIM_INTENTS)} WHERE status NOT IN ('prepared','rejected')"]
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT DISTINCT email FROM ({' UNION ALL '.join(parts)}) known WHERE email = ANY(%s)",
            (normalized,),
        )
        return {str(row["email"]).lower() for row in cur.fetchall()}


def _compute_email_usage_state(
    status: Any,
    has_pool_access_token: bool,
    ownership: dict[str, Any] | None,
) -> str:
    """与 ownership_queries.usage_state_sql() 保持完全一致的使用状态推导。"""
    if ownership and ownership.get("registered_account_id") is not None:
        return "bound" if ownership.get("current_match") else "replaced"
    if ownership and ownership.get("account_deleted"):
        return "account_deleted"
    if (ownership and ownership.get("has_success")) or has_pool_access_token:
        return "registered_unbound"
    pool_status = str(status or "")
    if pool_status == "used":
        return "used_unbound"
    return pool_status or "available"


def list_email_pool(request: PageRequest) -> dict:
    from core.storage.email.ownership_queries import (
        listing_ctes,
        lookup_address_ownership,
        normalized_sql,
        usage_state_sql,
    )

    filters = request.filters
    source = _text(filters.get("source")).lower()
    pool = _pool_union()
    scoped_pool = _pool_union(source) if (source and source in _POOL_SPECS) else pool
    visible = "COALESCE(p.status,'')<>'tombstone' AND COALESCE(p.data->>'pool_deleted_at','')=''"
    where: list[str] = [visible]
    params: list[Any] = []
    if source and source != "all" and source not in _POOL_SPECS:
        where.append("p.source = %s")
        params.append(source)
    status = _text(filters.get("status")).lower()
    if status:
        where.append("LOWER(COALESCE(p.status, '')) = %s")
        params.append(status)
    q = _text(filters.get("q"))
    if q:
        needle = f"%{q}%"
        where.append(
            "(p.email ILIKE %s OR COALESCE(p.status,'') ILIKE %s "
            "OR COALESCE(p.data->>'note','') ILIKE %s OR COALESCE(p.data->>'label','') ILIKE %s "
            "OR COALESCE(p.data->>'provider','') ILIKE %s OR COALESCE(p.data->>'import_batch_id','') ILIKE %s "
            "OR COALESCE(p.data->>'error','') ILIKE %s)"
        )
        params.extend((needle, needle, needle, needle, needle, needle, needle))
    imported = _text(filters.get("imported_date"))
    if imported:
        where.append("LEFT(COALESCE(p.data->>'imported_at', p.created_at), 10) = %s")
        params.append(imported[:10])
    used = _text(filters.get("used_date"))
    if used:
        where.append("LEFT(COALESCE(p.used_at, ''), 10) = %s")
        params.append(used[:10])
    address_sql = normalized_sql("p.email")
    usage_sql = usage_state_sql()
    usage = _text(filters.get("usage")).lower()
    has_usage_filter = usage in {"bound", "replaced", "account_deleted", "registered_unbound", "used_unbound"}
    if has_usage_filter:
        where.append(f"({usage_sql}) = %s")
        params.append(usage)
    clause = f" WHERE {' AND '.join(where)}"
    safe_pool_data = (
        "p.data - ARRAY['password','client_id','refresh_token','access_token','totp_secret','proxy_used',"
        "'code_url','copy_line','account_copy_line','original_line','api_key','api_base',"
        "'credential_ref','inbox_profile_id','inbox_locator','mailbox','mailbox_id','lease_id',"
        "'local_inbox_profile_id','local_acquisition_id','local_owner_kind','local_owner_id','butler_handoff']::text[] "
        "|| jsonb_build_object("
        "'has_password', NULLIF(BTRIM(COALESCE(p.data->>'password', '')), '') IS NOT NULL, "
        "'has_client_id', NULLIF(BTRIM(COALESCE(p.data->>'client_id', '')), '') IS NOT NULL, "
        "'has_refresh_token', NULLIF(BTRIM(COALESCE(p.data->>'refresh_token', '')), '') IS NOT NULL, "
        "'has_code_url', NULLIF(BTRIM(COALESCE(p.data->>'code_url', '')), '') IS NOT NULL)"
    )
    order_sql = "ORDER BY COALESCE(p.data->>'imported_at', p.created_at, p.used_at, '') DESC, p.id DESC LIMIT %s OFFSET %s"
    with _connect() as conn, conn.cursor() as cur:
        if has_usage_filter:
            from_sql = (
                f" FROM ({scoped_pool}) p LEFT JOIN selected_accounts a ON a.address={address_sql} "
                f"LEFT JOIN address_history h ON h.address={address_sql}"
            )
            ctes = listing_ctes(conn)
            cur.execute(f"{ctes} SELECT COUNT(*) AS total, MAX(p.updated_at) AS latest{from_sql}{clause}", params)
            aggregate = cur.fetchone()
            cur.execute(
                f"{ctes} SELECT p.source, p.id, p.email, p.created_at, p.updated_at, p.status, p.used_at, "
                f"a.id AS registered_account_id, ({safe_pool_data}) AS data, "
                f"a.account_status AS joined_account_status, ({usage_sql}) AS computed_usage_state"
                f"{from_sql}{clause} {order_sql}",
                (*params, request.limit, request.offset),
            )
            raw_rows = cur.fetchall()
        else:
            # 快路径：先对邮箱池分页，再仅按当页地址集合查账号与历史归属，避免全表扫描与 Nested Loop。
            cur.execute(f"SELECT COUNT(*) AS total, MAX(p.updated_at) AS latest FROM ({scoped_pool}) p{clause}", params)
            aggregate = cur.fetchone()
            cur.execute(
                f"SELECT p.source, p.id, p.email, p.created_at, p.updated_at, p.status, p.used_at, "
                f"NULL::bigint AS registered_account_id, ({safe_pool_data}) AS data, "
                f"(NULLIF(BTRIM(p.data->>'access_token'), '') IS NOT NULL) AS has_pool_access_token "
                f"FROM ({scoped_pool}) p{clause} {order_sql}",
                (*params, request.limit, request.offset),
            )
            raw_rows = [dict(row) for row in cur.fetchall()]
            if raw_rows:
                ownership = lookup_address_ownership(
                    conn, [str(row.get("email") or "").strip().lower() for row in raw_rows],
                )
                for row in raw_rows:
                    addr = str(row.get("email") or "").strip().lower()
                    own = ownership.get(addr)
                    has_pool_token = bool(row.pop("has_pool_access_token", False))
                    row["registered_account_id"] = own["registered_account_id"] if own else None
                    row["joined_account_status"] = own["joined_account_status"] if own else None
                    row["computed_usage_state"] = _compute_email_usage_state(
                        row.get("status"), has_pool_token, own,
                    )
        cur.execute(
            f"""
            SELECT 'source' AS facet, p.source AS value, COUNT(*) AS count FROM ({pool}) p WHERE {visible} GROUP BY p.source
            UNION ALL
            SELECT 'status', LOWER(COALESCE(p.status, '')), COUNT(*) FROM ({pool}) p WHERE {visible} GROUP BY 2
            """
        )
        facets = _facet_dict(cur.fetchall())
    sensitive = {
        "password", "client_id", "refresh_token", "access_token", "totp_secret", "proxy_used",
        "code_url", "copy_line", "account_copy_line", "original_line",
        "api_key", "api_base", "credential_ref", "inbox_profile_id", "inbox_locator", "mailbox", "mailbox_id", "lease_id",
        "local_inbox_profile_id", "local_acquisition_id", "local_owner_kind", "local_owner_id", "butler_handoff",
    }
    items = []
    for raw in raw_rows:
        source = str(raw["source"])
        spec = _POOL_SPECS[source]
        payload = dict(raw)
        usage_state = payload.pop("computed_usage_state")
        joined_status = payload.pop("joined_account_status")
        payload.pop("source", None)
        item = record_store.merge_row(spec, payload)
        item["source"] = source
        item["linked_account_status"] = joined_status or None
        item["usage_state"] = usage_state
        usage_details = {
            "bound": "该完整地址当前关联本地账号",
            "replaced": "该地址是现存账号的旧邮箱，账号当前使用其他地址",
            "account_deleted": "该完整地址曾保存账号，对应账号已不在本地",
            "registered_unbound": "该完整地址有注册历史，当前没有可关联的本地账号",
            "used_unbound": "已领取或尝试使用，尚未确认该完整地址注册成功",
        }
        if usage_state in usage_details:
            item["usage_detail"] = usage_details[usage_state]
        item["resource_meta"] = {
            "password": bool(item.get("has_password")),
            "client_id": bool(item.get("has_client_id")),
            "refresh_token": bool(item.get("has_refresh_token")),
            "code_url": bool(item.get("has_code_url")),
        }
        item["last_activity_at"] = item.get("used_at") or item.get("updated_at") or item.get("created_at")
        if source == "icloud_hide":
            remote_active = item.get("remote_active")
            item["remote_active"] = None if remote_active is None else str(remote_active).lower() not in {"false", "0", "no"}
            item["remote_label"] = item.get("label") or None
            item["synced_at"] = item.get("synced_at") or None
        for key in sensitive:
            item.pop(key, None)
        items.append(item)
    total = int(aggregate["total"] or 0)
    return {
        "ok": True,
        "items": items,
        "total": total,
        "page": max(1, int(request.page or 1)),
        "page_size": request.limit,
        "offset": request.offset,
        "limit": request.limit,
        "revision": _revision(total, aggregate["latest"], items),
        "facets": facets,
        "compact": True,
    }
