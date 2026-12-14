"""可信任 SQL 条件的集合写入；保留逐条不可替代的 RETURNING/计数语义。"""
from __future__ import annotations

from typing import Any, Iterable

from core.storage import records
from core.storage.record_tables.spec import TableSpec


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
