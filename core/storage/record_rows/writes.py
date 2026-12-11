"""基础行表新增、幂等更新与行版本检查。"""

from __future__ import annotations

import json
from typing import Any, Iterable

from core.storage import postgres as postgres_store
from core.storage import records
from core.storage.record_tables.spec import TableSpec


def insert_row(table: str | TableSpec, payload: dict, *, conn=None) -> int:
    spec = records._resolve(table)
    records.init()
    body = dict(payload or {})
    now = records._now()
    # 两个都用 setdefault：调用方给了就尊重它。迁移要保留历史时间戳，
    # 无条件盖成 now() 会把"这条记录上次何时变动"这个信息抹掉。
    body.setdefault("created_at", now)
    body.setdefault("updated_at", body["created_at"])
    promoted, rest = records._split(spec, body, partial=False)
    explicit_id = body.get("id")
    cols, vals = [], []
    if explicit_id is not None:
        cols.append("id")
        vals.append(int(explicit_id))
    for col, value in promoted.items():
        cols.append(col)
        vals.append(value)
    cols.append("data")
    vals.append(json.dumps(rest, ensure_ascii=False))
    rendered = ", ".join(postgres_store.quote_identifier(c) for c in cols)
    placeholders = ", ".join("%s::jsonb" if c == "data" else "%s" for c in cols)
    sql = f"INSERT INTO {records._qualified(spec)} ({rendered}) VALUES ({placeholders}) RETURNING id"

    def _run(cur):
        cur.execute(sql, vals)
        return int(cur.fetchone()["id"])

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)

def upsert_row_by(
    table: str | TableSpec,
    key: str,
    payload: dict,
    *,
    conn=None,
) -> int:
    """按唯一提升列原子新增或合并一行，返回行 ID。

    更新分支只覆盖本次 payload 明确给出的提升列，JSONB 则在数据库端合并；
    ``created_at`` 保留原值。它用于凭证、邮箱导入等天然幂等的写路径，避免
    ``SELECT`` 后 ``INSERT`` 的竞态窗口。
    """
    spec = records._resolve(table)
    if key not in spec.unique:
        raise ValueError(f"{spec.name} 的 {key!r} 不是唯一提升列")
    records.init()
    body = dict(payload or {})
    if body.get(key) is None:
        raise ValueError(f"{key} 不能为空")
    now = records._now()
    body.setdefault("created_at", now)
    body.setdefault("updated_at", now)
    promoted, rest = records._split(spec, body, partial=False)

    cols = list(promoted) + ["data"]
    vals = [promoted[col] for col in promoted] + [json.dumps(rest, ensure_ascii=False)]
    rendered = ", ".join(postgres_store.quote_identifier(col) for col in cols)
    placeholders = ", ".join("%s::jsonb" if col == "data" else "%s" for col in cols)
    target = postgres_store.quote_identifier("target")
    updates = []
    for col in promoted:
        if col in {key, "created_at"}:
            continue
        # Insert defaults are not update intent. In particular, an upsert of
        # an unrelated field must not clear an existing deactivated account.
        if col in spec.derived:
            sources, _ = spec.derived[col]
            if not any(source in body for source in sources):
                continue
        quoted = postgres_store.quote_identifier(col)
        updates.append(f"{quoted} = EXCLUDED.{quoted}")
    updates.append(f"data = {target}.data || EXCLUDED.data")
    quoted_key = postgres_store.quote_identifier(key)
    sql = (
        f"INSERT INTO {records._qualified(spec)} AS {target} ({rendered}) VALUES ({placeholders}) "
        f"ON CONFLICT ({quoted_key}) WHERE {quoted_key} IS NOT NULL DO UPDATE SET "
        f"{', '.join(updates)} RETURNING id"
    )

    def _run(cur):
        cur.execute(sql, vals)
        return int(cur.fetchone()["id"])

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)

def insert_row_if_absent(
    table: str | TableSpec,
    key: str,
    payload: dict,
    *,
    conn=None,
) -> int | None:
    """按唯一提升列新增；已存在时返回 ``None``，不会覆盖原记录。"""
    spec = records._resolve(table)
    if key not in spec.unique:
        raise ValueError(f"{spec.name} 的 {key!r} 不是唯一提升列")
    records.init()
    body = dict(payload or {})
    if body.get(key) is None:
        raise ValueError(f"{key} 不能为空")
    now = records._now()
    body.setdefault("created_at", now)
    body.setdefault("updated_at", body["created_at"])
    promoted, rest = records._split(spec, body, partial=False)
    cols = list(promoted) + ["data"]
    vals = [promoted[col] for col in promoted] + [json.dumps(rest, ensure_ascii=False)]
    rendered = ", ".join(postgres_store.quote_identifier(col) for col in cols)
    placeholders = ", ".join("%s::jsonb" if col == "data" else "%s" for col in cols)
    quoted_key = postgres_store.quote_identifier(key)
    sql = (
        f"INSERT INTO {records._qualified(spec)} ({rendered}) VALUES ({placeholders}) "
        f"ON CONFLICT ({quoted_key}) WHERE {quoted_key} IS NOT NULL DO NOTHING RETURNING id"
    )

    def _run(cur):
        cur.execute(sql, vals)
        row = cur.fetchone()
        return int(row["id"]) if row else None

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)

def patch_row(
    table: str | TableSpec,
    row_id: int,
    changes: dict,
    *,
    conn=None,
    remove_data_keys: Iterable[str] = (),
) -> bool:
    """只更新 changes 里出现的字段。

    JSONB `||` 是服务端合并：两个线程改不同字段不会互相覆盖，也不需要先读全量。
    """
    spec = records._resolve(table)
    records.init()
    sets, args = records._build_set_clause(
        spec, changes, partial=True, remove_data_keys=remove_data_keys,
    )
    args.append(int(row_id))
    sql = f"UPDATE {records._qualified(spec)} SET {', '.join(sets)} WHERE id = %s"

    def _run(cur):
        cur.execute(sql, args)
        return cur.rowcount > 0

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)

def patch_row_if_version(
    table: str | TableSpec,
    row_id: int,
    changes: dict,
    expected_version: str,
    *,
    conn=None,
) -> bool:
    """仅在行版本仍等于快照版本时更新一行。

    这是兼容迁移/旧 façade 的乐观保护，不是业务写入的同步机制。业务代码应当
    直接提交明确字段的 ``patch_row``，避免先读后写；这里则让仍需接收旧快照的
    一次性入口在并发变化后安全放弃过期写入。
    """
    spec = records._resolve(table)
    records.init()
    sets, args = records._build_set_clause(spec, changes, partial=True)
    args.extend((int(row_id), str(expected_version)))
    sql = (
        f"UPDATE {records._qualified(spec)} SET {', '.join(sets)} "
        "WHERE id = %s AND xmin::text = %s"
    )

    def _run(cur):
        cur.execute(sql, args)
        return cur.rowcount > 0

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)

def patch_rows_where(
    table: str | TableSpec,
    *,
    changes: dict,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
) -> int:
    """Update rows matching a trusted SQL predicate and return affected count."""
    spec = records._resolve(table)
    records.init()
    sets, args = records._build_set_clause(spec, changes, partial=True)
    args.extend(params)
    sql = f"UPDATE {records._qualified(spec)} SET {', '.join(sets)} WHERE {where}"

    def _run(cur):
        cur.execute(sql, args)
        return int(cur.rowcount)

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)

def patch_rows_where_returning(
    table: str | TableSpec,
    *,
    changes: dict,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
    id_only: bool = False,
) -> list[dict]:
    """批量部分更新并返回真正命中的业务行；id_only 仅返回 ID 字典。"""
    spec = records._resolve(table)
    records.init()
    sets, args = records._build_set_clause(spec, changes, partial=True)
    args.extend(params)
    projection = "id" if id_only else "*"
    sql = f"UPDATE {records._qualified(spec)} SET {', '.join(sets)} WHERE {where} RETURNING {projection}"

    def _run(cur):
        cur.execute(sql, args)
        return [dict(row) if id_only else records._merge(spec, row) for row in cur.fetchall()]

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)
