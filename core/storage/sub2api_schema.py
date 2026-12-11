"""Sub2API 存储初始化和历史目标回填。"""

from __future__ import annotations

import threading

from psycopg.rows import dict_row

from core.storage import postgres, sub2api_associations as associations
from core.storage.sub2api_job_model import _table
from core.storage.sub2api_repair_ownership import job_binding_matches


_READY = set()
_INIT_LOCK = threading.Lock()


def init():
    """建表跟随现有 PostgreSQL 的数据库保护和 schema 隔离。"""
    postgres.ensure_schema()
    key = (postgres.database_url(), postgres.schema_name())
    with _INIT_LOCK:
        if key in _READY:
            return
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (_table() + ":init",))
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {_table()} (
                id BIGSERIAL PRIMARY KEY, filename TEXT NOT NULL, backend TEXT NOT NULL,
                target_key BIGINT NOT NULL DEFAULT 0, remote_account_id BIGINT,
                account_id BIGINT, credential_id BIGINT, email TEXT NOT NULL DEFAULT '', generation TEXT NOT NULL,
                credential_scope JSONB,
                status TEXT NOT NULL DEFAULT 'pending', stage TEXT NOT NULL DEFAULT 'pending',
                error_code TEXT, error TEXT, trigger TEXT NOT NULL DEFAULT 'manual',
                attempt_count INTEGER NOT NULL DEFAULT 0, dispatch_no INTEGER NOT NULL DEFAULT 0,
                dispatch_requested BOOLEAN NOT NULL DEFAULT TRUE,
                task_id BIGINT, run_id BIGINT, next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                UNIQUE(filename,backend,target_key))""")
            cur.execute(
                f"ALTER TABLE {_table()} ADD COLUMN IF NOT EXISTS dispatch_requested BOOLEAN NOT NULL DEFAULT TRUE"
            )
            cur.execute(f"ALTER TABLE {_table()} ADD COLUMN IF NOT EXISTS credential_id BIGINT")
            cur.execute(f"ALTER TABLE {_table()} ADD COLUMN IF NOT EXISTS credential_scope JSONB")
            cur.execute(f"""CREATE UNIQUE INDEX IF NOT EXISTS sub2api_sync_credential_target
                ON {_table()} (credential_id,backend,target_key) WHERE credential_id IS NOT NULL""")
            cur.execute(f"CREATE INDEX IF NOT EXISTS sub2api_sync_jobs_due ON {_table()} (status,next_attempt_at)")
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {postgres.qualified("sub2api_monitor_repairs")} (
                backend TEXT NOT NULL, account_id BIGINT NOT NULL, data JSONB NOT NULL DEFAULT '{{}}',
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now(), PRIMARY KEY(backend,account_id))""")
            associations.initialize(cur)
            _backfill_credential_account_ids(cur)
        _READY.add(key)


def _backfill_credential_account_ids(cur):
    """仅从唯一且成功的历史目标补齐关联，不增加上传次数或改变同步状态。"""
    from core.storage import records

    credentials = postgres.qualified(records.CODEX_CREDENTIALS.name)
    cur.execute("SELECT to_regclass(%s) AS credential_table", (credentials,))
    if cur.fetchone()["credential_table"] is None:
        return
    cur.execute(f"""
        WITH targets AS (
            SELECT j.credential_id, MIN(j.remote_account_id) AS remote_id,
                   MIN(j.backend) AS backend, MIN(LOWER(BTRIM(j.email))) AS email
            FROM {_table()} j
            WHERE j.status NOT IN ('superseded','disconnected') AND j.remote_account_id > 0
              AND j.credential_id IS NOT NULL AND NOT {associations.deleted_job_sql("j")}
            GROUP BY j.credential_id
            HAVING COUNT(DISTINCT (j.backend, j.remote_account_id)) = 1
               AND COUNT(DISTINCT LOWER(BTRIM(email))) = 1
               AND BOOL_OR(status = 'success')
               AND BOOL_AND(COALESCE(error_code, '') <> 'sub2api_account_missing')
        )
        SELECT c.*, t.remote_id, t.backend, j.generation, j.credential_scope
        FROM targets t JOIN {credentials} c ON c.id=t.credential_id
        JOIN {_table()} j ON j.credential_id=c.id AND j.backend=t.backend AND j.remote_account_id=t.remote_id
        WHERE j.status='success' AND NOT {associations.deleted_job_sql("j")}
          AND LOWER(BTRIM(c.email))=t.email AND t.email<>'' AND t.backend<>''
          AND NULLIF(BTRIM(c.data->>'sub2api_account_id'), '') IS NULL
        ORDER BY c.id FOR UPDATE OF c
    """)
    proven = {row["id"]: (row["remote_id"], row["backend"], row["id"]) for row in cur.fetchall()
              if job_binding_matches(row, records.merge_row(records.CODEX_CREDENTIALS, row))}
    cur.executemany(f"""UPDATE {credentials}
        SET data=data || jsonb_build_object('sub2api_account_id', %s::bigint, 'sub2api_backend_identity', %s::text)
        WHERE id=%s""", proven.values())
