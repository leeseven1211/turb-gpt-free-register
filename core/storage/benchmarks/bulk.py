"""批量任务合成建数与样本终态操作。"""
from core.storage import postgres

from .isolation import require_isolated


def seed_accounts(count):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('registered_accounts')}
            (email,created_at,updated_at,archived,email_source,current_plan_type,plan_check_status,plan_check_ok,
             plus_promo_kind,data)
            SELECT 'bulk-benchmark-'||n||'@example.test','2026-10-15T12:00:00','2026-10-15T12:00:00',false,
              'synthetic','free','success',true,'none','{{"access_token":"synthetic"}}'::jsonb
            FROM generate_series(1,%s) n RETURNING id""", (count,))
        ids = [row[0] for row in cur.fetchall()]
    return ids


def analyze():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        for name in ("registered_accounts", "operation_tasks", "operation_runs"):
            cur.execute("ANALYZE " + postgres.qualified(name))


def finish_batch(batch_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='success' WHERE batch_id=%s", (batch_id,))
