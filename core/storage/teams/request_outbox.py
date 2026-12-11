"""Team 请求幂等回执和持久 outbox。"""
from __future__ import annotations


def request_receipt(key, *, path, fingerprint, conn=None):
    """先读原回执再验证业务环境；请求键在所有 Team 写接口间唯一。"""
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        r.records.advisory_xact_lock(db, f"team-request:{r.postgres.schema_name()}:{key}")
        row = r._one(db, f"SELECT * FROM {r.table('team_request_receipts')} WHERE idempotency_key=%s", (str(key),))
        if row and (row["path"] != path or row["fingerprint"] != fingerprint):
            r._error("idempotency_conflict", "幂等键已用于其他请求")
        return row


def save_request_receipt(key, *, path, fingerprint, response, status_code, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        old = r.request_receipt(key, path=path, fingerprint=fingerprint, conn=db)
        if old is not None:
            return old
        return r._one(db, f"""
            INSERT INTO {r.table('team_request_receipts')}
            (idempotency_key,path,fingerprint,response_json,status_code)
            VALUES (%s,%s,%s,%s::jsonb,%s) RETURNING *
        """, (str(key), path, fingerprint, r._json(response), int(status_code)))


def enqueue_outbox(kind, aggregate_type, aggregate_id, payload, *, dedupe_key, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        return r._one(db, f"""
            INSERT INTO {r.table('team_outbox')}(kind,aggregate_type,aggregate_id,payload,dedupe_key)
            VALUES (%s,%s,%s,%s::jsonb,%s)
            ON CONFLICT(dedupe_key) DO UPDATE SET dedupe_key=EXCLUDED.dedupe_key RETURNING *
        """, (kind, aggregate_type, int(aggregate_id), r._json(payload), dedupe_key))


def claim_outbox(*, limit=20, lease_seconds=60, worker_id=None, kinds=None):
    from core.storage.teams import repository as r

    with r.transaction() as conn:
        token = f"{worker_id or 'worker'}:{r.uuid.uuid4().hex}"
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
        return r._one(db, f"""
            UPDATE {r.table('team_outbox')} SET status='completed',lease_token=NULL,lease_until=NULL,updated_at=now()
            WHERE id=%s AND status='processing' AND lease_token=%s AND lease_until>now() RETURNING id
        """, (int(outbox_id), lease_token)) is not None


def release_outbox(outbox_id, lease_token, *, error=None, delay_seconds=5, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        return r._one(db, f"""
            UPDATE {r.table('team_outbox')} SET status='pending',lease_token=NULL,lease_until=NULL,
              available_at=now()+(%s * interval '1 second'),last_error=%s,updated_at=now()
            WHERE id=%s AND status='processing' AND lease_token=%s AND lease_until>now() RETURNING id
        """, (float(delay_seconds), str(error)[:1200] if error else None, int(outbox_id), lease_token)) is not None


def _task_and_outbox(db, kind, aggregate_type, aggregate_id, payload, *, task_factory=None, dedupe_key=None):
    from core.storage.teams import repository as r

    payload = {**payload, "request_key": payload.get("request_key") or f"{kind}:{aggregate_id}"}
    refs = dict(task_factory(db, kind, payload) or {}) if task_factory else {}
    payload.update({key: refs[key] for key in ("task_id", "run_id", "batch_id") if refs.get(key) is not None})
    outbox = r.enqueue_outbox(kind, aggregate_type, aggregate_id, payload,
                            dedupe_key=dedupe_key or payload["request_key"], conn=db)
    return refs, outbox
