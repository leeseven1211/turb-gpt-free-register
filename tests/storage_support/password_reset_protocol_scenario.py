"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
import json
import uuid
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def setUp_database_12(execution_id, fixture_account_id, fixture_email, source_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {pg.qualified('operation_tasks')} "
            "(task_uuid,source_system,source_id,task_type,target_type,account_id,email_snapshot,requested_action,status,data) "
            "VALUES (%s,'webui_runtime',%s,'password_change','account',%s,%s,'password_change','running',%s::jsonb) "
            "RETURNING id",
            (uuid.uuid4().hex, source_id, fixture_account_id, fixture_email, json.dumps({"steps": ["password"]})),
        )
        task_id = cur.fetchone()[0]
        cur.execute(
            f"INSERT INTO {pg.qualified('operation_runs')} "
            "(run_uuid,task_id,run_no,source_system,source_id,status,execution_id,account_id) "
            "VALUES (%s,%s,1,'webui_runtime',%s,'running',%s,%s) RETURNING id",
            (uuid.uuid4().hex, task_id, source_id, execution_id, fixture_account_id),
        )
        run_id = cur.fetchone()[0]
    return run_id
