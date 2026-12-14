"""Codex 受理事务测试的合成数据和独立数据库断言。"""
from core.storage import records
from core.storage.operations import common, store as operations


def seed_accounts():
    operations.reset_ready()
    operations.init()
    return [records.insert_row(records.ACCOUNTS, {
        "email": f"scope-{index}@example.test", "codex_status": "success",
    }) for index in range(2)]


def submission_facts():
    with common._connect() as connection, connection.cursor() as cursor:
        counts = {}
        for table in ("operation_batches", "operation_tasks", "operation_runs", "operation_events"):
            cursor.execute(f"SELECT count(*) AS count FROM {common._table(table)}")
            counts[table] = cursor.fetchone()["count"]
    rows = records.list_rows(records.ACCOUNTS, order_by="id")
    return counts, [(row["id"], row.get("codex_execution_status"), row.get("codex_active_run_id")) for row in rows]


def assert_restricted_batch(test, batch):
    test.assertFalse(any(hasattr(batch, name) for name in (
        "conn", "connection", "cursor", "execute", "commit", "rollback", "transaction",
    )))
