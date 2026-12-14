"""Team 请求幂等回执和持久 outbox。"""
from __future__ import annotations

import json

from sqlalchemy import insert, select
from core.storage.orm.domain_commands import columns, json_value, one
from core.storage.orm.team_entities import TeamReceipt

from core.storage.teams.outbox_queue import (
    claim_outbox as claim_outbox,
    complete_outbox as complete_outbox,
    enqueue_outbox as enqueue_outbox,
    release_outbox as release_outbox,
)


def request_receipt(key, *, path, fingerprint, conn=None):
    """先读原回执再验证业务环境；请求键在所有 Team 写接口间唯一。"""
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        r.records.advisory_xact_lock(db, f"team-request:{r.postgres.schema_name()}:{key}")
        row = one(db, select(*columns(TeamReceipt)).where(TeamReceipt.idempotency_key == str(key)))
        if row and (row["path"] != path or row["fingerprint"] != fingerprint):
            r._error("idempotency_conflict", "幂等键已用于其他请求")
        return row


def save_request_receipt(key, *, path, fingerprint, response, status_code, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        old = r.request_receipt(key, path=path, fingerprint=fingerprint, conn=db)
        if old is not None:
            return old
        return one(db, insert(TeamReceipt).values(
            idempotency_key=str(key), path=path, fingerprint=fingerprint,
            response_json=json_value(json.loads(r._json(response))), status_code=int(status_code),
        ).returning(*columns(TeamReceipt)))


def _task_and_outbox(db, kind, aggregate_type, aggregate_id, payload, *, task_factory=None, dedupe_key=None):
    from core.storage.teams import repository as r

    payload = {**payload, "request_key": payload.get("request_key") or f"{kind}:{aggregate_id}"}
    from core.storage.teams.work_unit import _scope
    with _scope(db) as capability:
        refs = dict(task_factory(capability, kind, payload) or {}) if task_factory else {}
    payload.update({key: refs[key] for key in ("task_id", "run_id", "batch_id") if refs.get(key) is not None})
    outbox = r.enqueue_outbox(kind, aggregate_type, aggregate_id, payload,
                            dedupe_key=dedupe_key or payload["request_key"], conn=db)
    return refs, outbox
