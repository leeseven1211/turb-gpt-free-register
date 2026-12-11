"""销售条目的变更事件。"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Any

from core.storage import records
from core.storage.sales.db import _json_value, _table, init


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _insert_event(cur, item_id: int, event: str, changes: dict) -> None:
    cur.execute(
        f"INSERT INTO {_table('sales_item_events')} (item_id, event, changes) VALUES (%s, %s, %s::jsonb)",
        (item_id, event or "patch", json.dumps(changes, default=_json_value, ensure_ascii=False)),
    )


def list_events(item_id: int) -> list[dict]:
    init()
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id, item_id, event, changes, created_at FROM {_table('sales_item_events')} WHERE item_id=%s ORDER BY id",
            (item_id,),
        )
        return [
            {
                "id": row["id"], "item_id": row["item_id"], "event": row["event"],
                "changes": row["changes"], "created_at": _iso(row["created_at"]),
            }
            for row in cur.fetchall()
        ]
