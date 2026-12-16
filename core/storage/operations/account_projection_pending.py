"""账号来源写入前准备同一业务域的投影待办表。"""
from __future__ import annotations

from core.storage import postgres, registration
from core.storage.operations import common


def prepare(*, legacy_schema: str | None = None) -> None:
    """DDL 仅在源事务开始前执行，独立兼容 schema 不初始化业务待办。"""
    schema = postgres.schema_name()
    if common._schema_name() != schema or legacy_schema not in (None, schema):
        return
    registration.init()
