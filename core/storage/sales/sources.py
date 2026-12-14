"""销售账号来源和原始记录身份约束。"""
from __future__ import annotations

import re
from typing import Any

from core.sales.errors import _error
from sqlalchemy import exists, func, select
from sqlalchemy.dialects.postgresql import insert

from core.storage import records
from core.storage.orm.session import orm_session
from core.storage.orm.domain_entities import SalesItem, SalesSource, entity_dict
from core.storage.sales.db import _json_value, _tx, _validate_bool, init


_SOURCE_ID_RE = re.compile(r"^[a-z0-9_-]{1,40}$")
_SOURCE_FIELDS = {"id", "name", "kind", "base_url", "auth_env", "enabled"}


def _public_source(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _json_value(row.get(key)) for key in (
        "id", "name", "kind", "base_url", "auth_env", "enabled",
        "created_at", "updated_at",
    )}


def list_sources() -> list[dict]:
    init()
    with records.transaction() as conn, orm_session(conn) as session:
        return [_public_source(entity_dict(row)) for row in session.scalars(select(SalesSource).order_by(SalesSource.id))]


def save_source(data: dict, *, conn=None) -> dict:
    if not isinstance(data, dict):
        raise _error("invalid_field", "来源数据必须是对象")
    source_id = str(data.get("id") or "").strip().lower()
    if not _SOURCE_ID_RE.fullmatch(source_id):
        raise _error("invalid_source_id", "来源 id 只能包含小写字母、数字、下划线和短横线")
    kind = str(data.get("kind") or ("local" if source_id == "local" else "remote"))
    if kind not in {"local", "remote"}:
        raise _error("invalid_field", "来源 kind 必须是 local 或 remote")
    unknown = set(data) - _SOURCE_FIELDS
    if unknown:
        raise _error("invalid_field", f"不支持的来源字段: {sorted(unknown)[0]}")
    enabled = data.get("enabled", True)
    _validate_bool("enabled", enabled)
    values = dict(id=source_id, name=str(data.get("name") or source_id), kind=kind,
                  base_url=str(data.get("base_url") or ""), auth_env=str(data.get("auth_env") or ""),
                  enabled=enabled, updated_at=func.now())
    statement = insert(SalesSource).values(**values)
    statement = statement.on_conflict_do_update(
        index_elements=[SalesSource.id],
        set_={name: getattr(statement.excluded, name) for name in values if name != "id"},
    ).returning(SalesSource)
    with _tx(conn) as tx, orm_session(tx) as session:
        return _public_source(entity_dict(session.scalars(statement).one()))


def get_source(source_id: str, *, conn=None) -> dict | None:
    with _tx(conn) as tx, orm_session(tx) as session:
        row = session.scalars(select(SalesSource).where(SalesSource.id == source_id)).first()
        return _public_source(entity_dict(row)) if row else None


def has_source_items(source_id: str, *, conn=None) -> bool:
    """来源身份约束包含释放项，避免把历史改绑到另一部署。"""
    with _tx(conn) as tx, orm_session(tx) as session:
        return bool(session.scalar(select(exists().where(SalesItem.source_id == source_id))))
