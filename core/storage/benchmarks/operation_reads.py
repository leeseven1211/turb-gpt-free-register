"""任务读取基准的隔离账号和统计信息。"""
from core.storage import records
from core.storage.operations import store

from .isolation import require_isolated


def seed_accounts():
    require_isolated()
    with records.transaction() as conn:
        ids = [records.insert_row(records.ACCOUNTS, {"email": f"read-benchmark-{n}@example.test"}, conn=conn) for n in range(1000)]
    return ids


def analyze():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute("ANALYZE " + store._table("operation_tasks"))
        cur.execute("ANALYZE " + store._table("operation_runs"))
