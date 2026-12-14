"""基础映射实体的新增、幂等写入和行版本检查。"""
from __future__ import annotations

from typing import Iterable

from core.storage import records
from core.storage.orm.record_commands import conflict_insert, insert_entity, patch_entity
from core.storage.orm.record_statements import promoted_values
from core.storage.record_rows.bulk import (
    patch_rows_where as patch_rows_where,
    patch_rows_where_returning as patch_rows_where_returning,
)
from core.storage.record_tables.spec import TableSpec


def _insert_values(spec, payload, *, upsert=False):
    body = dict(payload or {})
    now = records._now()
    body.setdefault("created_at", now)
    body.setdefault("updated_at", now if upsert else body["created_at"])
    promoted, rest = records._split(spec, body, partial=False)
    return body, {**promoted_values(spec, promoted), "data": rest}


def insert_row(table: str | TableSpec, payload: dict, *, conn=None) -> int:
    spec = records._resolve(table)
    records.init()
    body, values = _insert_values(spec, payload)
    if body.get("id") is not None:
        values["id"] = int(body["id"])
    return insert_entity(spec, values, conn)


def upsert_row_by(table: str | TableSpec, key: str, payload: dict, *, conn=None) -> int:
    """唯一提升列原子新增或合并，保留旧 created_at 与未出现的派生字段。"""
    spec = records._resolve(table)
    if key not in spec.unique:
        raise ValueError(f"{spec.name} 的 {key!r} 不是唯一提升列")
    records.init()
    body, values = _insert_values(spec, payload, upsert=True)
    if body.get(key) is None:
        raise ValueError(f"{key} 不能为空")
    return conflict_insert(spec, key, values, body, conn)


def insert_row_if_absent(table: str | TableSpec, key: str, payload: dict, *, conn=None) -> int | None:
    """唯一提升列冲突时返回 None，完全保留原行。"""
    spec = records._resolve(table)
    if key not in spec.unique:
        raise ValueError(f"{spec.name} 的 {key!r} 不是唯一提升列")
    records.init()
    body, values = _insert_values(spec, payload)
    if body.get(key) is None:
        raise ValueError(f"{key} 不能为空")
    return conflict_insert(spec, key, values, body, conn, ignore=True)


def patch_row(
    table: str | TableSpec,
    row_id: int,
    changes: dict,
    *,
    conn=None,
    remove_data_keys: Iterable[str] = (),
) -> bool:
    """命名提升列与 JSONB 片段在数据库中一次合并，不预读整行。"""
    spec = records._resolve(table)
    records.init()
    return patch_entity(spec, row_id, changes, conn, remove_data_keys=remove_data_keys)


def patch_row_if_version(
    table: str | TableSpec,
    row_id: int,
    changes: dict,
    expected_version: str,
    *,
    conn=None,
) -> bool:
    """在当前事务内一次按 xmin 保护更新，不预读、不隐藏提交。"""
    spec = records._resolve(table)
    records.init()
    return patch_entity(spec, row_id, changes, conn, expected_version=str(expected_version))
