"""销售条目的变更事件。"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import insert, select

from core.storage import records
from core.storage.orm.session import orm_session
from core.storage.orm.domain_entities import SalesEvent, entity_dict
from core.storage.sales.db import _json_value, init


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
    changes = json.loads(json.dumps(changes, default=_json_value, ensure_ascii=False))
    with orm_session(cur.connection) as session:
        session.execute(insert(SalesEvent).values(item_id=item_id, event=event or "patch", changes=changes))


def list_events(item_id: int) -> list[dict]:
    init()
    with records.transaction() as conn, orm_session(conn) as session:
        return [
            {**entity_dict(row), "created_at": _iso(row.created_at)}
            for row in session.scalars(select(SalesEvent).where(SalesEvent.item_id == item_id).order_by(SalesEvent.id))
        ]
