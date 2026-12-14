"""按映射实体读取基础行表，结果在会话内还原为业务字典。"""
from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import Text, bindparam, func, select
from sqlalchemy.dialects.postgresql import ARRAY

from core.storage import records
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import ROW_VERSION, promoted_values, row_session, mapped_clause, mapped_order
from core.storage.record_tables.spec import TableSpec
from core.storage.task_query_context import readonly_task_query


def _read_one(spec, statement, conn, include_version):
    with row_session(conn) as session:
        result = session.execute(statement).first()
        if result is None:
            return None
        row = entity_row(spec, result[0])
        if include_version:
            row["__record_version"] = result[1]
        return records._merge(spec, row)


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
    model = record_model(spec)
    excluded_data = tuple(dict.fromkeys(str(key) for key in data_exclude if str(key)))
    excluded_columns = {str(key) for key in exclude_columns if str(key)}
    projection = bool(excluded_data or excluded_columns)
    if projection:
        columns = [model.id, *(getattr(model, key) for key in spec.promoted if key not in excluded_columns)]
        data = model.data.op("-")(bindparam("record_excluded_data", list(excluded_data), type_=ARRAY(Text)))
        statement = select(*columns, data.label("data"))
    else:
        statement = select(model)
    if include_version:
        statement = statement.add_columns(ROW_VERSION.label("__record_version"))
    if where is not None and where is not False and (not isinstance(where, str) or where):
        statement = statement.where(mapped_clause(model, where, params))
    statement = statement.order_by(*mapped_order(model, order_by))
    if limit is not None:
        statement = statement.limit(int(limit))
    if offset:
        statement = statement.offset(int(offset))
    with row_session(conn) as session:
        result = session.execute(statement)
        if projection:
            return [records._merge(spec, dict(row)) for row in result.mappings()]
        rows = []
        for result_row in result:
            row = entity_row(spec, result_row[0])
            if include_version:
                row["__record_version"] = result_row[1]
            rows.append(records._merge(spec, row))
        return rows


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
    model = record_model(spec)
    statement = select(model).where(model.id == int(row_id))
    if include_version:
        statement = statement.add_columns(ROW_VERSION)
    if for_update:
        statement = statement.with_for_update()
    return _read_one(spec, statement, conn, include_version)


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
    model = record_model(spec)
    field = getattr(model, column)
    bound = bindparam("record_lookup", value, type_=field.type)
    if spec.promoted[column].startswith("JSONB") and isinstance(value, str):
        bound = promoted_values(spec, {column: value})[column]
    clause = func.lower(field) == func.lower(bound) if lower else field == bound
    statement = select(model).where(clause).limit(1)
    if include_version:
        statement = statement.add_columns(ROW_VERSION)
    if for_update:
        statement = statement.with_for_update()
    return _read_one(spec, statement, conn, include_version)


def count_rows(table: str | TableSpec, *, where: str = "", params: Iterable[Any] = (), conn=None) -> int:
    spec = records._resolve(table)
    records.init()
    model = record_model(spec)
    statement = select(func.count()).select_from(model)
    if where is not None and where is not False and (not isinstance(where, str) or where):
        statement = statement.where(mapped_clause(model, where, params))
    with row_session(conn) as session:
        return int(session.scalar(statement))
