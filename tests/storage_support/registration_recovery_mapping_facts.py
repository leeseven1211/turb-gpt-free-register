"""注册超时恢复的隔离事实准备与独立数据库观测。"""

from psycopg.rows import dict_row

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def age_run(run_id: int, *, recent_heartbeat: bool = False) -> None:
    require_isolated()
    with postgres.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f'''UPDATE {postgres.qualified('registration_runs')}
            SET started_at=now()-interval '2 hours',created_at=now()-interval '3 hours',
                heartbeat_at=CASE WHEN %s THEN now() ELSE NULL END WHERE id=%s''',
                    (recent_heartbeat, run_id))


def recovery_run_facts(run_id: int) -> dict:
    require_isolated()
    with postgres.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f'''SELECT status,completed_at,heartbeat_at,error_code
            FROM {postgres.qualified('registration_runs')} WHERE id=%s''', (run_id,))
        return dict(cur.fetchone())
