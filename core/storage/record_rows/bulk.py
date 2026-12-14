"""映射实体的集合写入：一次更新/删除、一次 RETURNING，不逐行回查。"""
from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import delete, update

from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import patch_values, row_session, mapped_clause
from core.storage.record_tables.spec import TableSpec


def _update(spec, changes, where, params):
    model = record_model(spec)
    return update(model).where(mapped_clause(model, where, params)).values(
        **patch_values(spec, model, changes),
    ).execution_options(synchronize_session=False)


def patch_rows_where(
    table: str | TableSpec,
    *,
    changes: dict,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
) -> int:
    """按既有可信谓词更新集合，返回准确命中数。"""
    from core.storage import records

    spec = records._resolve(table)
    records.init()
    with row_session(conn) as session:
        return int(session.execute(_update(spec, changes, where, params)).rowcount)


def patch_rows_where_returning(
    table: str | TableSpec,
    *,
    changes: dict,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
    id_only: bool = False,
) -> list[dict]:
    """返回真正命中的业务行；ID 投影不加载 JSONB 或合并业务字段。"""
    from core.storage import records

    spec = records._resolve(table)
    records.init()
    model = record_model(spec)
    statement = _update(spec, changes, where, params)
    with row_session(conn) as session:
        if id_only:
            return [dict(row) for row in session.execute(statement.returning(model.id)).mappings()]
        return [records._merge(spec, entity_row(spec, entity))
                for entity in session.scalars(statement.returning(model))]


def delete_rows_where_returning(
    table: str | TableSpec,
    *,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
) -> list[dict]:
    """删除命中行并在同一条 SQL 中返回删除前内容。"""
    from core.storage import records

    spec = records._resolve(table)
    records.init()
    model = record_model(spec)
    statement = delete(model).where(mapped_clause(model, where, params)).returning(model)
    statement = statement.execution_options(synchronize_session=False)
    with row_session(conn) as session:
        return [records._merge(spec, entity_row(spec, entity)) for entity in session.scalars(statement)]
