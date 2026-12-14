"""共享受理测试的同事务执行、来源计数和运行数据变更。"""
from contextlib import contextmanager
from core.storage.operations import bulk_submission, common
from tests.storage_support.isolation import require_isolated


class SharedSubmissionFacts:
    def __init__(self, connection):
        self.__connection = connection

    def create_specs(self, specs):
        return bulk_submission.create_specs(specs, conn=self.__connection)

    def original_source_counts(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_tasks')} WHERE source_id LIKE 'bulk-test:%'")
            tasks = cur.fetchone()['n']
            cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_events')} "
                        f"WHERE task_id IN (SELECT id FROM {common._table('operation_tasks')} WHERE source_id LIKE 'bulk-test:%')")
            return tasks, cur.fetchone()['n']

    def write_runtime_only_data(self, first):
        with self.__connection.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_runs')} "
                        "SET data=data || '{\"remote_intent\":{\"synthetic\":true},\"failure_context\":\"synthetic\"}'::jsonb WHERE id=%s", (first['run_id'],))
            cur.execute(f"UPDATE {common._table('operation_tasks')} "
                        "SET data=data || '{\"failure_context\":\"synthetic\"}'::jsonb WHERE id=%s", (first['task_id'],))

    def allowlist_source_count(self):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_tasks')} WHERE source_id='allowlist'")
            return cur.fetchone()['n']

    def close(self):
        self.__connection = None


@contextmanager
def submission_scope():
    require_isolated()
    with common._connect() as conn:
        work = SharedSubmissionFacts(conn)
        try:
            yield work
        finally:
            work.close()
