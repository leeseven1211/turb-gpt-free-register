"""结果投影测试的历史状态与独立数据库读数。"""
import json

from core import account_task_store
from core.storage.operations import common, store
from core.storage.operations.result_projection import public_result_status_sql
from tests.storage_support.isolation import require_isolated


def set_legacy_unknown_result(task_id):
    require_isolated()
    with account_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {account_task_store._table('account_action_tasks')} SET status='request_unknown', "
                    "result_summary=%s::jsonb,error='邮箱取码超时' WHERE id=%s",
                    (store._json({'cause_code': 'email_otp_failed'}), task_id))


def public_status_samples(values):
    """真实 SQL 投影结果，不经 Python 状态映射或列表读模型。"""
    require_isolated()
    samples = []
    with store._connect() as conn, conn.cursor() as cur:
        for partial in (False, True):
            summary = {"requested_status": "partial_success"} if partial else {}
            for value in values:
                cur.execute(f"SELECT {public_result_status_sql('%s', '%s::jsonb')} AS status",
                            (value, store._json(summary), value))
                samples.append((value, summary, cur.fetchone()["status"]))
    return samples


def raw_run_summary(run_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT result_summary FROM {store._table('operation_runs')} WHERE id=%s", (run_id,))
        return cur.fetchone()["result_summary"]


def replace_run_receipt_data(run_id, data):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET data=%s::jsonb WHERE id=%s",
                    (json.dumps(data), run_id))


def stale_running_run(run_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_runs')} SET status='running', "
                     "heartbeat_at=now()-interval '1 hour' WHERE id=%s", (run_id,))


def earliest_run_id():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_runs')} ORDER BY id")
        return cur.fetchone()["id"]


def latest_run_id():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_runs')} ORDER BY id DESC LIMIT 1")
        return cur.fetchone()["id"]
