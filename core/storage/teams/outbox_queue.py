"""Team 出站事件的事务写入、租约和回执。"""
from __future__ import annotations

import uuid
import json
from datetime import timedelta

from sqlalchemy import func, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.domain_commands import columns, json_value, one
from core.storage.orm.team_entities import TeamOutbox

from core.storage.teams.notifications import signal_change


def enqueue_outbox(kind, aggregate_type, aggregate_id, payload, *, dedupe_key, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        statement = insert(TeamOutbox).values(kind=kind, aggregate_type=aggregate_type,
            aggregate_id=int(aggregate_id), payload=json_value(json.loads(r._json(payload))), dedupe_key=dedupe_key)
        event = one(db, statement.on_conflict_do_update(index_elements=[TeamOutbox.dedupe_key],
            set_={"dedupe_key": statement.excluded.dedupe_key}).returning(*columns(TeamOutbox)))
        if event["status"] == "pending":
            signal_change(db)
        return event


def claim_outbox(*, limit=20, lease_seconds=60, worker_id=None, kinds=None):
    from core.storage.teams import repository as r

    with r.transaction() as conn:
        token = f"{worker_id or 'worker'}:{uuid.uuid4().hex}"
        return r._all(conn, f"""
            WITH ready AS (
                SELECT id FROM {r.table('team_outbox')}
                WHERE ((status='pending' AND available_at<=now())
                   OR (status='processing' AND lease_until<=now()))
                  AND (%s::text[] IS NULL OR kind=ANY(%s::text[]))
                ORDER BY available_at,id FOR UPDATE SKIP LOCKED LIMIT %s
            )
            UPDATE {r.table('team_outbox')} o SET status='processing',lease_token=%s,
              lease_until=now()+(%s * interval '1 second'),attempts=attempts+1,updated_at=now()
            FROM ready WHERE o.id=ready.id RETURNING o.*
        """, (list(kinds) if kinds else None, list(kinds) if kinds else None,
              int(limit), token, int(lease_seconds)))


def complete_outbox(outbox_id, lease_token, *, result=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        return one(db, update(TeamOutbox).where(
            TeamOutbox.id == int(outbox_id), TeamOutbox.status == "processing",
            TeamOutbox.lease_token == lease_token, TeamOutbox.lease_until > func.now(),
        ).values(status="completed", lease_token=None, lease_until=None, updated_at=func.now()).returning(TeamOutbox.id)) is not None


def release_outbox(outbox_id, lease_token, *, error=None, delay_seconds=5, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        released = one(db, update(TeamOutbox).where(
            TeamOutbox.id == int(outbox_id), TeamOutbox.status == "processing",
            TeamOutbox.lease_token == lease_token, TeamOutbox.lease_until > func.now(),
        ).values(status="pending", lease_token=None, lease_until=None,
                 available_at=func.now() + timedelta(seconds=float(delay_seconds)),
                 last_error=str(error)[:1200] if error else None, updated_at=func.now()).returning(TeamOutbox.id)) is not None
        if released:
            signal_change(db)
        return released


def _task_and_outbox(db, kind, aggregate_type, aggregate_id, payload, *, task_factory=None, dedupe_key=None):
    payload = {**payload, "request_key": payload.get("request_key") or f"{kind}:{aggregate_id}"}
    refs = dict(task_factory(db, kind, payload) or {}) if task_factory else {}
    payload.update({key: refs[key] for key in ("task_id", "run_id", "batch_id") if refs.get(key) is not None})
    outbox = enqueue_outbox(kind, aggregate_type, aggregate_id, payload,
                            dedupe_key=dedupe_key or payload["request_key"], conn=db)
    return refs, outbox
