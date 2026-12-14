"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
import json
import uuid
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def make_owner_database_3(execution_id, fixture_account_id, fixture_email, resource_family, source_id, task_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        if task_id is None:
            cur.execute(
                f"INSERT INTO {pg.qualified('operation_tasks')} "
                "(task_uuid,source_system,source_id,task_type,target_type,account_id,email_snapshot,"
                "requested_action,status,data) VALUES (%s,'webui_runtime',%s,'password_change',"
                "'account',%s,%s,'password_change','running',%s::jsonb) RETURNING id",
                (uuid.uuid4().hex, source_id, fixture_account_id, fixture_email, "{}"),
            )
            task_id = cur.fetchone()[0]
        cur.execute(
            f"SELECT COALESCE(MAX(run_no), 0) + 1 FROM {pg.qualified('operation_runs')} WHERE task_id=%s",
            (task_id,),
        )
        run_no = cur.fetchone()[0]
        cur.execute(
            f"INSERT INTO {pg.qualified('operation_runs')} "
            "(run_uuid,task_id,run_no,source_system,source_id,status,execution_id,account_id,resource_family) "
            "VALUES (%s,%s,%s,'webui_runtime',%s,'running',%s,%s,%s) RETURNING id",
            (uuid.uuid4().hex, task_id, run_no, source_id, execution_id, fixture_account_id, resource_family),
        )
        run_id = cur.fetchone()[0]
    return run_id


def end_owner_database_1(fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {pg.qualified('operation_runs')} SET status='failed' WHERE id=%s",
            (fixture_owner["operation_run_id"],),
        )
        cur.execute(
            f"DELETE FROM {pg.qualified('account_operation_leases')} WHERE run_id=%s",
            (fixture_owner["operation_run_id"],),
        )


def operation_task_id_database_1(run_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT task_id FROM {pg.qualified('operation_runs')} WHERE id=%s",
            (run_id,),
        )
        return cur.fetchone()[0]


def completion_task_ids_database_2(recovery_id):
    from core.storage.accounts import password_recovery as store
    cipher, _ = store._cipher()
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT credential_ciphertext FROM {pg.qualified('account_password_recoveries')} WHERE id=%s",
            (recovery_id,),
        )
        payload = json.loads(cipher.decrypt(cur.fetchone()[0].encode()))
    return payload
