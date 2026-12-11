"""基础行表原子领取与删除。"""

from __future__ import annotations

from typing import Any, Iterable

from core.storage import records
from core.storage.record_tables.spec import TableSpec


def claim_row(
    table: str | TableSpec,
    row_id: int,
    *,
    changes: dict,
    guard: str,
    guard_params: Iterable[Any] = (),
    conn=None,
) -> bool:
    """条件更新实现原子抢占：guard 不成立就不改，返回 False。

    取代"读出来判断状态再写回"的两步写法——那种写法在两个进程之间没有互斥，
    两边都会读到 idle 然后都以为抢到了。
    """
    spec = records._resolve(table)
    records.init()
    sets, args = records._build_set_clause(spec, changes, partial=True)
    args.append(int(row_id))
    args.extend(guard_params)
    sql = (f"UPDATE {records._qualified(spec)} SET {', '.join(sets)} "
           f"WHERE id = %s AND ({guard}) RETURNING id")

    def _run(cur):
        cur.execute(sql, args)
        return cur.fetchone() is not None

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)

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

def delete_rows(table: str | TableSpec, ids: Iterable[int], *, conn=None) -> int:
    spec = records._resolve(table)
    records.init()
    wanted = [int(i) for i in ids]
    if not wanted:
        return 0
    sql = f"DELETE FROM {records._qualified(spec)} WHERE id = ANY(%s)"

    def _run(cur):
        cur.execute(sql, (wanted,))
        return cur.rowcount

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)

def delete_rows_where_returning(
    table: str | TableSpec,
    *,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
) -> list[dict]:
    """删除命中行并返回删除前内容，便于 API 准确报告和清理单个附属文件。"""
    spec = records._resolve(table)
    records.init()
    sql = f"DELETE FROM {records._qualified(spec)} WHERE {where} RETURNING *"

    def _run(cur):
        cur.execute(sql, list(params))
        return [records._merge(spec, row) for row in cur.fetchall()]

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with records._connect() as own, own.cursor() as cur:
        return _run(cur)
