"""账号批量受理的固定事务与数据库投影观测，兼容 PostgreSQL 标识符引号。"""
from contextlib import contextmanager
import re
from unittest.mock import patch
from psycopg import Cursor
from core.bulk_operations import adapters
from core.storage import records
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def _normalize(statement):
    return re.sub(r'"([^\"]+)"', r'\1', str(statement)).strip().casefold()


class SubmissionObservation:
    def __init__(self, connection):
        self.__connection = connection
        self.claim_projections = []

    def submit(self, targets, context):
        original = Cursor.execute
        target = re.escape(_normalize(records._qualified(records.ACCOUNTS)))

        def observed(cursor, query, params=None, **kwargs):
            result = original(cursor, query, params, **kwargs)
            statement = _normalize(query)
            if re.match(rf'^update\s+{target}(?:\s|$)', statement) and re.search(r'\breturning\b', statement):
                wildcard = bool(re.search(r'\breturning\s+(?:[\w.]+\.)?\*', statement))
                self.claim_projections.append({
                    "projection_features": ["all_columns"] if wildcard else [],
                    "returned_columns": [column.name for column in cursor.description],
                })
            return result

        with patch.object(Cursor, "execute", observed):
            return adapters.submit_chunk(self.__connection, targets, context)

    def prepare(self, targets, context, *, preflight_only=False):
        return adapters.prepare_many(targets, context=context, conn=self.__connection,
                                     preflight_only=preflight_only)

    def submit_targets(self, targets, context):
        return adapters.submit_chunk(self.__connection, targets, context)

    def inherit_handoff_child(self, parent):
        from core.storage.operations import bulk
        bulk.lock_managed_target(self.__connection, parent["id"])
        child = store.create_runtime_task(task_type="password_setup", account_id=1,
            email="bulk-1@example.test", source_system="webui_runtime", source_id="managed-handoff-child",
            data={"steps": ["password"]}, conn=self.__connection)
        bulk.inherit_managed_run(self.__connection, child["run"]["id"], source_run_id=parent["id"],
                                step_key="password_setup", parent_task_id=parent["task_id"])
        return child

    def owned_run(self, run_id):
        with self.__connection.cursor() as cur:
            cur.execute(f"SELECT t.id AS task_id,t.task_type,t.source_system,t.status AS task_status,"
                        f"t.last_run_id,r.account_id,r.data,r.status FROM {store._table('operation_tasks')} t "
                        f"JOIN {store._table('operation_runs')} r ON r.task_id=t.id WHERE r.id=%s", (run_id,))
            return cur.fetchone()

    def account(self, account_id):
        return records.get_row(records.ACCOUNTS, account_id, conn=self.__connection)


@contextmanager
def submission_scope():
    require_isolated()
    with store._connect() as conn:
        yield SubmissionObservation(conn)
