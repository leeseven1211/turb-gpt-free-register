"""子地址库存、容量、母资源及旧生成记录的读取。"""
from __future__ import annotations

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store, records as record_store
from core.storage.email import address_allocations as store


def read_inventory_capacity(selected: str, *, account_id: str, profile_usable) -> dict | None:
    """在原连接内汇总通过固定收件配置校验的库存。"""
    table = record_store.ICLOUD_HIDE_POOL if selected == "icloud_hide" else record_store.OUTLOOK_POOL
    parents = postgres_store.qualified(table.name)
    ledger = postgres_store.qualified(record_store.EMAIL_ADDRESS_ALLOCATIONS.name)
    profiles = postgres_store.qualified(record_store.EMAIL_INBOX_PROFILES.name)
    conditions, values = store.inventory_eligibility(selected,
        account_ids=[account_id] if selected == "icloud_hide" and account_id else None)
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS parents, to_regclass(%s) AS ledger, to_regclass(%s) AS profiles", (parents, ledger, profiles))
        if not all(cur.fetchone().values()):
            return None
        cur.execute(f"""SELECT profile.id, profile.state, profile.connector, profile.credential_ref, profile.data,
                   count(*) AS stock, array_agg(DISTINCT a.parent_id) AS parent_ids
            FROM {ledger} a JOIN {parents} p ON p.id = a.parent_id
            JOIN {profiles} profile ON profile.id = a.inbox_profile_id
            WHERE {' AND '.join(conditions)} GROUP BY profile.id""", values)
        eligible_parents, secret_cache, remaining = set(), {}, 0
        for row in cur.fetchall():
            profile = {**dict(row.get("data") or {}), **dict(row)}
            if profile_usable(profile, selected, secret_cache=secret_cache):
                remaining += int(row["stock"])
                eligible_parents.update(row["parent_ids"])
        cur.execute(f"SELECT count(*) AS issued FROM {ledger} WHERE source = %s", (selected,))
        issued = int(cur.fetchone()["issued"])
    parent_count = len(eligible_parents)
    return {"remaining": remaining, "parent_count": parent_count,
            "remaining_parent_count": parent_count, "issued": issued}


def read_generation_capacity(selected: str, *, account_id: str, max_children: int, tag_length: int) -> dict | None:
    table = record_store.ICLOUD_HIDE_POOL if selected == "icloud_hide" else record_store.OUTLOOK_POOL
    parent_table = postgres_store.qualified(table.name)
    ledger_table = postgres_store.qualified(record_store.EMAIL_ADDRESS_ALLOCATIONS.name)
    profiles_table = postgres_store.qualified(record_store.EMAIL_INBOX_PROFILES.name)
    conditions = ["COALESCE(p.status, 'available') IN ('available', 'used', 'replaced', 'reserved')",
                  "COALESCE(p.data->>'remote_active', 'true') <> 'false'",
                  "COALESCE(p.data->>'archived', 'false') <> 'true'",
                  "COALESCE(p.data->>'email_invalid', 'false') <> 'true'",
                  "COALESCE(p.data->>'disabled_reason', '') NOT IN ('remote_inactive', 'remote_missing', 'manual_disabled')",
                  "COALESCE(p.data->'derivation_policy'->>'enabled', 'true') <> 'false'",
                  "position('+' in split_part(p.email, '@', 1)) = 0",
                  "position('@' in p.email) > 1",
                  "octet_length(split_part(p.email, '@', 1)) + 1 + COALESCE((p.data->'derivation_policy'->>'tag_length')::integer, %s) <= 64",
                  "octet_length(p.email) + 1 + COALESCE((p.data->'derivation_policy'->>'tag_length')::integer, %s) <= 254",
                  "(p.data->'derivation_policy'->>'inbox_profile_id' IS NULL OR profile.state = 'active')"]
    values = [selected, max_children, tag_length, tag_length]
    if selected == "outlook":
        conditions += ["COALESCE(NULLIF(BTRIM(p.data->>'client_id'), ''), NULLIF(BTRIM(p.data->>'clientId'), '')) IS NOT NULL",
                       "COALESCE(NULLIF(BTRIM(p.data->>'refresh_token'), ''), NULLIF(BTRIM(p.data->>'refreshToken'), '')) IS NOT NULL"]
    else:
        conditions.append("NULLIF(BTRIM(p.account_id), '') IS NOT NULL")
        if account_id:
            conditions.append("p.account_id = %s")
            values.append(account_id)
    # 不调用 record_store.init：容量预览仅执行 SELECT，缺失新表视为尚无可用容量。
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS parents, to_regclass(%s) AS ledger, to_regclass(%s) AS profiles",
                    (parent_table, ledger_table, profiles_table))
        relations = cur.fetchone()
        if not all(relations.values()):
            return None
        cur.execute(f"""
            WITH issued AS (
                SELECT parent_id, count(*) AS amount FROM {ledger_table}
                WHERE source = %s GROUP BY parent_id
            ), eligible AS (
                SELECT COALESCE(issued.amount, 0) AS issued,
                       GREATEST(0, COALESCE((p.data->'derivation_policy'->>'max_children')::bigint, %s)) AS ceiling
                FROM {parent_table} p LEFT JOIN issued ON issued.parent_id = p.id
                LEFT JOIN {profiles_table} profile ON profile.id = (p.data->'derivation_policy'->>'inbox_profile_id')::bigint
                WHERE {' AND '.join(conditions)}
            )
            SELECT count(*) AS parent_count, count(*) FILTER (WHERE ceiling > issued) AS remaining_parent_count,
                   COALESCE(sum(GREATEST(0, ceiling - issued)), 0) AS remaining,
                   COALESCE(sum(issued), 0) AS issued FROM eligible
        """, values)
        return {key: int(value) for key, value in cur.fetchone().items()}


def read_parent_allocation_counts(source: str) -> tuple[list[dict], dict]:
    groups = store.parent_allocation_counts(source=source)
    tables = {"icloud_hide": record_store.ICLOUD_HIDE_POOL, "outlook": record_store.OUTLOOK_POOL,
              "generic_api": record_store.GENERIC_API_POOL, "cloudflare_domain": record_store.DOMAIN_POOL}
    parent_rows = {}
    with record_store.transaction() as conn, conn.cursor() as cur:
        for parent_source in dict.fromkeys(row["source"] for row in groups):
            spec = tables.get(parent_source)
            ids = [int(row["parent_id"]) for row in groups if row["source"] == parent_source]
            if spec and ids:
                cur.execute(f"SELECT id, email, data->'derivation_policy' AS policy, COALESCE(data->>'email_invalid', 'false') = 'true' AS email_invalid FROM {postgres_store.qualified(spec.name)} WHERE id = ANY(%s)", (ids,))
                parent_rows.update({(parent_source, int(row["id"])): row for row in cur.fetchall()})
    return groups, parent_rows


def read_allocation_page(filters: dict, *, limit: int, offset: int) -> tuple[list[dict], int]:
    rows = store.list_allocations(**filters, limit=limit, offset=offset)
    clauses, values = store.allocation_filters(**filters)
    total = record_store.count_rows(record_store.EMAIL_ADDRESS_ALLOCATIONS, where=" AND ".join(clauses), params=values)
    return rows, total


def read_inbox_routes(targets: list[str]) -> list[dict]:
    return record_store.list_rows(
        record_store.EMAIL_ADDRESS_ALLOCATIONS,
        where="source = %s AND (address_norm = ANY(%s) OR LOWER(parent_address) = ANY(%s))",
        params=("icloud_hide", targets, targets), order_by="id DESC",
    )


def read_generation_request(request_id: str, *, conn) -> dict | None:
    return record_store.get_row_by(record_store.EMAIL_ADDRESS_GENERATION_REQUESTS,
        "request_id", request_id, conn=conn)


def read_legacy_generation_allocations(request_id: str, *, conn) -> list[dict]:
    return record_store.list_rows(record_store.EMAIL_ADDRESS_ALLOCATIONS,
        where="data->>'generation_request_id' = %s", params=(request_id,), order_by="id ASC", conn=conn)


def parent_has_allocations(source, parent_id, *, conn=None):
    return bool(store.list_allocations(source=source, parent_id=int(parent_id), limit=1, conn=conn))
