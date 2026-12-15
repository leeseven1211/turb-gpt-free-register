"""账号操作 API 的独立持久化读数与预检查询计数。"""
import uuid
from contextlib import contextmanager
from unittest.mock import patch

from psycopg import Cursor
from core.storage import accounts, codex, records
from core.storage.operations import common, legacy_task_store, store
from core.storage.orm import legacy_task_entities as orm
from tests.storage_support.isolation import require_isolated


def seed_legacy_batch(*, action_type: str, trigger: str) -> str:
    """准备单个历史账号任务所属的批次，供投影与结算用例使用。"""
    require_isolated(legacy_task_store._SCHEMA)
    legacy_task_store.init()
    batch_id = uuid.uuid4().hex
    with legacy_task_store._connect() as conn:
        orm.add(conn, orm.LegacyBatch, {
            "id": batch_id, "action_type": action_type, "trigger": trigger,
            "total_count": 1, "created_at": legacy_task_store._now(),
        }, returning=False)
    return batch_id


def seed_unified_live_check():
    require_isolated()
    store.init()
    return store.create_runtime_task(task_type="live_check", account_id=None, email="", trigger="test")


def retry_receipt_run(task_id, run_id):
    require_isolated()
    store.finish_run(run_id, status="failed", error="测试重跑")
    return store.retry_runtime_task(task_id)


def finish_receipt_run(run_id):
    require_isolated()
    store.finish_run(run_id, status="failed", error="测试完成")


def delete_receipt_task(task_id):
    require_isolated()
    return store.delete_tasks([task_id])


def seed_valid_codex_credential(email):
    require_isolated()
    codex.save_codex_credential_record(f"codex-{email}-free.json", {
        "email": email,
        "type": "codex",
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "expired": "2099-01-01T00:00:00Z",
    })


def credential_by_filename(filename):
    require_isolated()
    return records.get_row_by(records.CODEX_CREDENTIALS, "filename", filename)


def token_refresh_submission_facts():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT batch_type,requested_count,created_by FROM {common._table('operation_batches')}")
        batches = [dict(row) for row in cur.fetchall()]
        cur.execute(f"SELECT r.account_id,t.task_type,t.trigger,r.data FROM {common._table('operation_runs')} r "
                    f"JOIN {common._table('operation_tasks')} t ON t.id=r.task_id ORDER BY r.account_id")
        return batches, list(cur.fetchall())


def account_task_count(account_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS count FROM {common._table('operation_tasks')} WHERE account_id=%s", (account_id,))
        return cur.fetchone()["count"]


@contextmanager
def measure_account_preflight_reads():
    table = f"{require_isolated()}.{records.ACCOUNTS.name}"
    reads = []
    original_execute = Cursor.execute

    def count_reads(cursor, query, *args, **kwargs):
        result = original_execute(cursor, query, *args, **kwargs)
        # ORM 展开映射列，按实际预检的数组谓词和锁序识别成功执行的批量读取。
        sql = " ".join(str(query).replace('"', '').split())
        if (sql.startswith("SELECT ") and f" FROM {table} WHERE {table}.id = ANY (" in sql
                and sql.endswith(f" ORDER BY {table}.id FOR UPDATE")):
            reads.append(True)
        return result

    with patch.object(Cursor, "execute", count_reads):
        yield reads


def initialize_records():
    require_isolated()
    records.init()


def reset_records():
    require_isolated()
    records.reset_ready()
    records.init()


def seed_pending_twofa(email):
    require_isolated()
    account_id = accounts.insert_account(email=email, access_token="fixture-at")
    if not accounts.stage_account_totp_secret(email, "fixture-candidate"):
        raise AssertionError("隔离账号未保存待确认状态")
    return account_id


def seed_diagnostic_task():
    require_isolated(legacy_task_store._SCHEMA)
    with patch.object(legacy_task_store, "_sync_operation_task"):
        return legacy_task_store.create_task(
            task_type="twofa_retry", account_id=None, email="diagnostic@example.test", trigger="test",
        )


def last_diagnostic_event(task_id):
    require_isolated(legacy_task_store._SCHEMA)
    with legacy_task_store._connect() as conn:
        rows = orm.read(conn, orm.LegacyEvent, orm.LegacyEvent.task_id == task_id)
    return max(rows, key=lambda row: row["id"])
