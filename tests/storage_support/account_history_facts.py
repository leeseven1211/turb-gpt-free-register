"""账号历史与集合回滚的独立 SQL 事实，固定实体且不接收 SQL。"""
from core.storage import postgres
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def submission_counts():
    require_isolated()
    with common._connect() as connection, connection.cursor() as cursor:
        counts = []
        for table in ("operation_batches", "operation_tasks", "operation_runs"):
            cursor.execute(f"SELECT count(*) AS n FROM {common._table(table)}")
            counts.append((table, cursor.fetchone()["n"]))
        return counts


def task_history(task_id):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT task_uuid,status,account_id FROM {postgres.qualified('operation_tasks')} WHERE id=%s", (task_id,),
        )
        task = tuple(cursor.fetchone())
        counts = []
        for table in ("operation_runs", "operation_events"):
            cursor.execute(f"SELECT count(*) FROM {postgres.qualified(table)} WHERE task_id=%s", (task_id,))
            counts.append(cursor.fetchone()[0])
        return task, counts


def settlement_receipt(run_id):
    require_isolated()
    with common._connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"SELECT * FROM {common._table('operation_settlement_receipts')} WHERE run_id=%s", (run_id,))
        return dict(cursor.fetchone())


def diagnostic_revision_and_receipts(run_id):
    require_isolated()
    with common._connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT count(*) AS n FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s", (run_id,),
        )
        count = cursor.fetchone()["n"]
        cursor.execute(f"SELECT * FROM {common._table('operation_settlement_receipts')} WHERE run_id=%s", (run_id,))
        return count, [dict(row) for row in cursor.fetchall()]


def active_scope_account_ids(spec):
    require_isolated()
    from core.storage.accounts import cleanup, query

    selections = []
    for where, params in (query.compile_query(spec), cleanup.scope_predicate("0", "non_plus", "non_team")):
        with postgres.connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                f"SELECT a.id FROM {postgres.qualified('registered_accounts')} a WHERE {where} ORDER BY a.id DESC", params,
            )
            selections.append([row[0] for row in cursor.fetchall()])
    return selections


def native_concurrency_policy():
    require_isolated()
    from core.operations import concurrency

    with postgres.connect() as connection:
        return concurrency._policy(connection)
