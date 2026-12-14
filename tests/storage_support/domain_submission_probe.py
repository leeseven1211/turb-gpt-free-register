"""账号领域受理的固定回滚探针与独立事务读数。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.bulk_operations.adapters import submit_chunk
from core.storage import records
from core.storage.operations import bulk_common as common, store
from tests.storage_support.isolation import require_isolated


@contextmanager
def fail_after_queue_projection(account_ids, observed):
    require_isolated()
    original = store.create_runtime_tasks_many

    def rollback(specs, *, conn):
        receipts = original(specs, conn=conn)
        observed["receipt_count"] = len(receipts)
        observed["accounts"] = [records.get_row(records.ACCOUNTS, account_id, conn=conn)
                                for account_id in account_ids]
        raise RuntimeError("模拟提交后事务失败")

    with patch.object(store, "create_runtime_tasks_many", side_effect=rollback):
        yield


def submit(targets, context):
    require_isolated()
    with common.connect() as conn:
        return submit_chunk(conn, targets, context)


def rollback_facts(account_ids):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        accounts = [records.get_row(records.ACCOUNTS, account_id, conn=conn) for account_id in account_ids]
        cur.execute(f"SELECT count(*) AS total FROM {common.table('operation_tasks')}")
        tasks = cur.fetchone()["total"]
        cur.execute(f"SELECT count(*) AS total FROM {common.table('operation_runs')}")
        runs = cur.fetchone()["total"]
        return accounts, [tasks, runs]
