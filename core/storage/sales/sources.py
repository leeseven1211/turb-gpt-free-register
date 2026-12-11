"""销售账号来源和原始记录身份约束。"""
from __future__ import annotations

import re
from typing import Any

from core.sales.errors import _error
from core.storage import records
from core.storage.sales.db import _json_value, _table, _tx, _validate_bool, init


_SOURCE_ID_RE = re.compile(r"^[a-z0-9_-]{1,40}$")
_SOURCE_FIELDS = {"id", "name", "kind", "base_url", "auth_env", "enabled"}


def _public_source(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _json_value(row.get(key)) for key in (
        "id", "name", "kind", "base_url", "auth_env", "enabled",
        "created_at", "updated_at",
    )}


def list_sources() -> list[dict]:
    init()
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('sales_sources')} ORDER BY id")
        return [_public_source(row) for row in cur.fetchall()]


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
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {_table('sales_sources')}
                (id, name, kind, base_url, auth_env, enabled, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, now())
            ON CONFLICT (id) DO UPDATE SET
                name=EXCLUDED.name, kind=EXCLUDED.kind, base_url=EXCLUDED.base_url,
                auth_env=EXCLUDED.auth_env, enabled=EXCLUDED.enabled, updated_at=now()
            RETURNING *
            """,
            (
                source_id, str(data.get("name") or source_id), kind,
                str(data.get("base_url") or ""), str(data.get("auth_env") or ""), enabled,
            ),
        )
        return _public_source(cur.fetchone())


def get_source(source_id: str, *, conn=None) -> dict | None:
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('sales_sources')} WHERE id=%s", (source_id,))
        row = cur.fetchone()
        return _public_source(row) if row else None


def has_source_items(source_id: str, *, conn=None) -> bool:
    """来源身份约束包含释放项，避免把历史改绑到另一部署。"""
    with _tx(conn) as tx, tx.cursor() as cur:
        cur.execute(f"SELECT EXISTS(SELECT 1 FROM {_table('sales_items')} WHERE source_id=%s) AS found",
                    (source_id,))
        return bool(cur.fetchone()["found"])
