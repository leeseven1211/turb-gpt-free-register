"""按身份、筛选和分页条件读取基础行表。"""

from __future__ import annotations

from typing import Any, Iterable

from core.storage import postgres as postgres_store
from core.storage import records
from core.storage.record_tables.spec import TableSpec
from core.storage.task_query_context import readonly_task_query


def list_rows(
    table: str | TableSpec,
    *,
    where: str = "",
    params: Iterable[Any] = (),
    order_by: str = "id DESC",
    limit: int | None = None,
    offset: int = 0,
    conn=None,
    include_version: bool = False,
    data_exclude: Iterable[str] = (),
    exclude_columns: Iterable[str] = (),
) -> list[dict]:
    spec = records._resolve(table)
    if not readonly_task_query():
        records.init()
    excluded_data = tuple(dict.fromkeys(str(key) for key in data_exclude if str(key)))
    excluded_columns = {str(key) for key in exclude_columns if str(key)}
    if excluded_data or excluded_columns:
        columns = ["id", *(col for col in spec.promoted if col not in excluded_columns)]
        selected = ", ".join(postgres_store.quote_identifier(col) for col in columns)
        selected += ", (data - %s::text[]) AS data"
        if include_version:
            selected += ", xmin::text AS __record_version"
        select_args: list[Any] = [list(excluded_data)]
    else:
        selected = "*, xmin::text AS __record_version" if include_version else "*"
        select_args = []
    sql = f"SELECT {selected} FROM {records._qualified(spec)}"
    if where:
        sql += f" WHERE {where}"
    sql += f" ORDER BY {order_by}"
    args = [*select_args, *params]
    if limit is not None:
        sql += " LIMIT %s"
        args.append(int(limit))
    if offset:
        sql += " OFFSET %s"
        args.append(int(offset))
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return [records._merge(spec, row) for row in cur.fetchall()]
    with records._connect() as own, own.cursor() as cur:
        cur.execute(sql, args)
        return [records._merge(spec, row) for row in cur.fetchall()]

def get_row(
    table: str | TableSpec,
    row_id: int,
    *,
    conn=None,
    include_version: bool = False,
    for_update: bool = False,
) -> dict | None:
    spec = records._resolve(table)
    if for_update and conn is None:
        raise ValueError("for_update 需要调用者提供事务连接")
    records.init()
    selected = "*, xmin::text AS __record_version" if include_version else "*"
    sql = f"SELECT {selected} FROM {records._qualified(spec)} WHERE id = %s"
    if for_update:
        sql += " FOR UPDATE"
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, (int(row_id),))
            return records._merge(spec, cur.fetchone())
    with records._connect() as own, own.cursor() as cur:
        cur.execute(sql, (int(row_id),))
        return records._merge(spec, cur.fetchone())

def get_row_by(
    table: str | TableSpec,
    column: str,
    value: Any,
    *,
    lower: bool = False,
    conn=None,
    include_version: bool = False,
    for_update: bool = False,
) -> dict | None:
    spec = records._resolve(table)
    if column not in spec.promoted:
        raise ValueError(f"{spec.name} 没有提升列 {column!r}，无法按它查询")
    if for_update and conn is None:
        raise ValueError("for_update 需要调用者提供事务连接")
    records.init()
    col = postgres_store.quote_identifier(column)
    clause = f"lower({col}) = lower(%s)" if lower else f"{col} = %s"
    selected = "*, xmin::text AS __record_version" if include_version else "*"
    sql = f"SELECT {selected} FROM {records._qualified(spec)} WHERE {clause} LIMIT 1"
    if for_update:
        sql += " FOR UPDATE"
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, (value,))
            return records._merge(spec, cur.fetchone())
    with records._connect() as own, own.cursor() as cur:
        cur.execute(sql, (value,))
        return records._merge(spec, cur.fetchone())

def count_rows(table: str | TableSpec, *, where: str = "", params: Iterable[Any] = (), conn=None) -> int:
    spec = records._resolve(table)
    records.init()
    sql = f"SELECT count(*) AS n FROM {records._qualified(spec)}"
    if where:
        sql += f" WHERE {where}"
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, list(params))
            return int(cur.fetchone()["n"])
    with records._connect() as own, own.cursor() as cur:
        cur.execute(sql, list(params))
        return int(cur.fetchone()["n"])
