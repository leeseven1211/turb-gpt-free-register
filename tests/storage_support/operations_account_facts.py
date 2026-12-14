"""账号操作 API 的独立持久化读数与预检查询计数。"""
from contextlib import contextmanager
from unittest.mock import patch

from psycopg import Cursor
from core.storage import records
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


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
    require_isolated()
    reads = []
    original_execute = Cursor.execute

    def count_reads(cursor, query, *args, **kwargs):
        if str(query).startswith(f"SELECT * FROM {records._qualified(records.ACCOUNTS)} WHERE id=ANY"):
            reads.append(True)
        return original_execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", count_reads):
        yield reads


def initialize_records():
    require_isolated()
    records.init()


def reset_records():
    require_isolated()
    records.reset_ready()
    records.init()
