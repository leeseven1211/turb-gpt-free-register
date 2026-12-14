"""原生重跑回归使用的有限事务能力，连接和游标不会逸出。"""
from contextlib import contextmanager
from importlib import import_module
from core.storage import records
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


class RetryTransaction:
    def __init__(self, connection):
        self.__connection = connection

    def close(self):
        self.__connection = None

    def retry(self, specs):
        return import_module("core.storage.operations.bulk_retry_tasks").retry_tasks_many(self.__connection, specs)

    def prepare(self, specs, **kwargs):
        return import_module("core.storage.operations.bulk_retry_tasks").prepare_retry_tasks_many(self.__connection, specs, **kwargs)

    def commit_selected(self, selected):
        return import_module("core.storage.operations.bulk_retry_tasks").commit_retry_tasks_many(self.__connection, selected)

    def lock_parents(self, task_ids, **kwargs):
        return import_module("core.storage.operations.bulk_retry_tasks").lock_retry_parents_many(self.__connection, task_ids, **kwargs)

    def update_account(self, account_id, changes):
        return records.patch_row(records.ACCOUNTS, account_id, changes=changes, conn=self.__connection)

    def mark_task_running(self, task_id):
        self.__connection.execute(f"UPDATE {store._table('operation_tasks')} SET status='running' WHERE id=%s", (task_id,))

    def mark_task_deactivated(self, task_id):
        self.__connection.execute(f"UPDATE {store._table('operation_tasks')} SET target_status='account_deactivated' WHERE id=%s", (task_id,))

    def mark_task_legacy(self, task_id):
        self.__connection.execute(f"UPDATE {store._table('operation_tasks')} SET source_system='account_action_tasks' WHERE id=%s", (task_id,))

    def set_task_status(self, task_id, status):
        self.__connection.execute(f"UPDATE {store._table('operation_tasks')} SET status=%s WHERE id=%s", (status, task_id))

    def set_run_status(self, run_id, status):
        self.__connection.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s", (status, run_id))

    def fail_ninth_attempt(self, run_id):
        self.__connection.execute(f"UPDATE {store._table('operation_runs')} SET status='failed',run_no=9 WHERE id=%s", (run_id,))

    def bind_registration_source(self, run_id, job_id):
        self.__connection.execute(f"UPDATE {store._table('operation_runs')} SET status='partial_success',source_id=%s WHERE id=%s",
                                  (str(job_id), run_id))

    def mark_managed_target(self, run_id):
        self.__connection.execute(f"UPDATE {store._table('operation_runs')} SET data=data || %s::jsonb WHERE id=%s",
                                  (store._json({"bulk_target_round_id": 991}), run_id))

    def assign_task_batch(self, task, batch):
        self.__connection.execute(f"UPDATE {store._table('operation_tasks')} SET batch_id=%s WHERE id=%s", (batch["id"], task["task_id"]))
        self.__connection.execute(f"UPDATE {store._table('operation_runs')} SET batch_id=%s WHERE id=%s", (batch["id"], task["run_id"]))

    def fail_all_tasks_and_runs(self):
        self.__connection.execute(f"UPDATE {store._table('operation_runs')} SET status='failed'")
        self.__connection.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed'")

    def lock_run(self, run_id):
        self.__connection.execute(f"SELECT id FROM {store._table('operation_runs')} WHERE id=%s FOR UPDATE", (run_id,)).fetchone()

    def lock_task(self, task_id):
        self.__connection.execute(f"SELECT id FROM {store._table('operation_tasks')} WHERE id=%s FOR UPDATE", (task_id,))

    def touch_task(self, task_id):
        self.__connection.execute(f"UPDATE {store._table('operation_tasks')} SET updated_at=now() WHERE id=%s", (task_id,))

    def lock_first_account(self):
        return records.get_row(records.ACCOUNTS, 1, conn=self.__connection, for_update=True)

    def projection_queue_batches(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT batch_id FROM {store._table('operation_projection_queue')} ORDER BY batch_id")
            return [row["batch_id"] for row in cur.fetchall()]


@contextmanager
def retry_scope():
    require_isolated()
    with store._connect() as conn:
        work = RetryTransaction(conn)
        try:
            yield work
        finally:
            work.close()
