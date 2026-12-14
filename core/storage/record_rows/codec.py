"""提升列与 JSONB 之间的行转换。"""

from __future__ import annotations

import json
from typing import Any, Iterable

from core.storage import postgres as postgres_store
from core.storage import records
from core.storage.record_tables.spec import TableSpec


# 只读派生字段允许返回给调用方，但不能写回业务表。
_NEVER_PERSIST = {"copy_line", "account_copy_line", "__record_version", "token_state"}

def _jsonb_fragment(value: Any, spec: TableSpec) -> dict[str, Any]:
    """规范化显式 ``data`` 片段，避免把系统/提升字段塞回 JSONB。

    ``data`` 是兼容扁平 payload 的 JSONB 扩展入口，而不是另一份完整记录。
    因此其中的提升列、派生列、行 ID 和内部快照版本都必须丢弃；否则一次
    ``data`` 合并可能绕过 ``_NEVER_PERSIST``，或者让同一个字段同时存在于列和
    JSONB 两处，读回时产生语义漂移。
    """
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            value = {}
    if not isinstance(value, dict):
        return {}
    blocked = set(spec.promoted) | set(spec.generated) | {"id", "data"} | _NEVER_PERSIST
    return {key: item for key, item in value.items() if key not in blocked}

def _split(spec: TableSpec, payload: dict, *, partial: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    """把扁平 payload 拆成 (提升列, data)。

    partial=True 表示这是一次部分更新：payload 里没出现的字段一律不碰。
    """
    promoted: dict[str, Any] = {}
    for col in spec.promoted:
        if col in spec.derived:
            sources, fn = spec.derived[col]
            if partial and not any(s in payload for s in sources):
                continue
            promoted[col] = fn(payload)
        elif col in payload:
            promoted[col] = payload[col]
    # 只有调用方明确传入的 data 才会作为 JSONB 片段合并；它仍需走同一套
    # 保留字段过滤，不能借 nested data 绕过派生/展示字段的持久化约束。
    rest = records._jsonb_fragment(payload.get("data"), spec)
    rest.update({
        k: v for k, v in payload.items()
        if k not in spec.promoted and k not in spec.generated
        and k not in ("id", "data") and k not in _NEVER_PERSIST
    })
    return promoted, rest

def _build_set_clause(
    spec: TableSpec,
    changes: dict,
    *,
    partial: bool,
    remove_data_keys: Iterable[str] = (),
) -> tuple[list[str], list[Any]]:
    """把一次改动翻译成 SET 片段。JSONB `||` 走服务端合并，不需要先读全量。"""
    promoted, rest = records._split(spec, dict(changes or {}), partial=partial)
    sets: list[str] = []
    args: list[Any] = []
    for col, value in promoted.items():
        sets.append(f"{postgres_store.quote_identifier(col)} = %s")
        args.append(value)
    data_keys_to_remove = tuple(dict.fromkeys(str(key) for key in remove_data_keys if str(key)))
    if rest or data_keys_to_remove:
        data_expression = "data"
        if rest:
            data_expression += " || %s::jsonb"
            args.append(json.dumps(rest, ensure_ascii=False))
        if data_keys_to_remove:
            data_expression = f"({data_expression}) - %s::text[]"
            args.append(list(data_keys_to_remove))
        sets.append(f"data = {data_expression}")
    if "updated_at" not in promoted:
        sets.append(f"{postgres_store.quote_identifier('updated_at')} = %s")
        args.append(records._now())
    return sets, args

def _merge(spec: TableSpec, row: dict | None) -> dict | None:
    """把一行还原成调用方看到的扁平 dict。"""
    if row is None:
        return None
    data = row.get("data")
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except (TypeError, ValueError):
            data = {}
    out: dict[str, Any] = dict(data or {})
    out["id"] = row.get("id")
    if "__record_version" in row:
        # 仅供迁移/兼容快照写入做乐观并发保护；普通查询不选择该系统列。
        out["__record_version"] = row.get("__record_version")
    for col in spec.promoted:
        # 派生列只服务查询，不回灌到 payload，避免制造 payload 里本不存在的字段
        if col in spec.derived:
            continue
        out[col] = row.get(col)
    return out

def merge_row(table: str | TableSpec, row: dict | None) -> dict | None:
    """把 SQL 返回行恢复成业务扁平字典，供只读仓储复用。"""
    return records._merge(records._resolve(table), row)

def _resolve(table: str | TableSpec) -> TableSpec:
    if isinstance(table, TableSpec):
        return table
    spec = records._BY_NAME.get(str(table))
    if spec is None:
        raise ValueError(f"未知表: {table!r}")
    return spec
