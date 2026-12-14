"""专用领取语句：保持单语句候选锁、SKIP LOCKED 与 UPDATE RETURNING。"""
from __future__ import annotations

from typing import Any, Iterable

from core.storage.record_tables.spec import TableSpec


def claim_next_row(
    table: str | TableSpec,
    *,
    changes: dict,
    where: str,
    params: Iterable[Any] = (),
    order_by: str = "id",
    conn=None,
) -> dict | None:
    """用 ``FOR UPDATE SKIP LOCKED`` 原子领取一个符合条件的最早记录。"""
    from core.storage import records

    spec = records._resolve(table)
    records.init()
    sets, set_args = records._build_set_clause(spec, changes, partial=True)
    args = [*params, *set_args]
    sql = (
        f"WITH candidate AS (SELECT id FROM {records._qualified(spec)} WHERE {where} "
        f"ORDER BY {order_by} FOR UPDATE SKIP LOCKED LIMIT 1) "
        f"UPDATE {records._qualified(spec)} AS target SET {', '.join(sets)} "
        "FROM candidate WHERE target.id = candidate.id RETURNING target.*"
    )
    def _run(cur):
        cur.execute(sql, args)
        return records._merge(spec, cur.fetchone())

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)
