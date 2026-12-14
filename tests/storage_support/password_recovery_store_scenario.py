"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
import json
import uuid
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def setUp_database_14(fixture_account_id, fixture_attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET account_id=%s, checkpoint='otp_confirmed', private_context=%s::jsonb WHERE id=%s",
                    (fixture_account_id, json.dumps({"password": "Old-login-1", "password_state": "confirmed", "preserve": 42}), fixture_attempt_id))


def _operation_run_database_1(action, execution_id, fixture_account_id, fixture_attempt_id, fixture_email, source, source_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {pg.qualified('operation_tasks')} (task_uuid,source_system,source_id,task_type,target_type,account_id,attempt_id,email_snapshot,requested_action,status) VALUES (%s,%s,%s,%s,'account',%s,%s,%s,%s,'running') RETURNING id",
                    (uuid.uuid4().hex, source, source_id, action, fixture_account_id, fixture_attempt_id, fixture_email, action))
        task_id = cur.fetchone()[0]
        cur.execute(f"INSERT INTO {pg.qualified('operation_runs')} (run_uuid,task_id,run_no,source_system,source_id,status,execution_id,account_id) VALUES (%s,%s,1,%s,%s,'running',%s,%s) RETURNING id",
                    (uuid.uuid4().hex, task_id, source, source_id, execution_id,
                     None if source == "registration_jobs" else fixture_account_id))
        return cur.fetchone()[0]


def _candidate_session_database_8(fixture_attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET checkpoint='otp_confirmed' WHERE id=%s",
                    (fixture_attempt_id,))
