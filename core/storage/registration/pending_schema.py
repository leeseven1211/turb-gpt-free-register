"""注册事实第三版增量迁移，由原初始化事务持锁执行。"""

from core.storage import registration


def install(cur) -> None:
    pending = registration._table('registration_projection_pending')
    events = registration._table('registration_events')
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {pending} (
            id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            kind TEXT NOT NULL CHECK (kind IN ('job','fact','account','legacy_task')),
            source_id BIGINT NOT NULL,
            payload JSONB NOT NULL DEFAULT '{{}}'::jsonb,
            generation BIGINT NOT NULL DEFAULT 0,
            attempts BIGINT NOT NULL DEFAULT 0,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            available_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            leased_until TIMESTAMPTZ
        )
    """)
    cur.execute(f"CREATE INDEX IF NOT EXISTS registration_projection_pending_due_idx "
                f"ON {pending} (available_at, id)")
    cur.execute(f"CREATE INDEX IF NOT EXISTS registration_projection_pending_source_idx "
                f"ON {pending} (kind, source_id, id)")
    cur.execute(f"CREATE INDEX IF NOT EXISTS registration_events_job_id_idx "
                f"ON {events} (job_id, id) WHERE job_id IS NOT NULL")
    cur.execute(f"CREATE INDEX IF NOT EXISTS registration_events_run_id_idx "
                f"ON {events} (run_id, id) WHERE run_id IS NOT NULL")


def mark_applied(cur) -> None:
    versions = registration._table(registration._SCHEMA_MIGRATIONS)
    cur.execute(f"INSERT INTO {versions} (version) VALUES (3) ON CONFLICT DO NOTHING")
