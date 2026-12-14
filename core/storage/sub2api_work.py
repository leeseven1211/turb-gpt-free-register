"""Sub2API 事务内的命名能力与凭证读取。"""
from contextlib import contextmanager

from core.storage import records
from core.storage.operations import bulk_submission, store as operations
from core.storage.operations.submission import submit_operation


def credential_reference(filename, credential_id=None, *, conn=None, for_update=False):
    if credential_id:
        return records.get_row(records.CODEX_CREDENTIALS, int(credential_id), conn=conn, for_update=for_update)
    return records.get_row_by(records.CODEX_CREDENTIALS, "filename", filename, conn=conn, for_update=for_update)


class Sub2ApiWork:
    def __init__(self, connection):
        self.__connection = connection

    def _connection(self):
        if self.__connection is None:
            raise RuntimeError("Sub2API 工作单元已离开事务范围")
        return self.__connection

    def _close(self):
        self.__connection = None

    def credential_reference(self, filename, credential_id=None, *, for_update=False):
        return credential_reference(filename, credential_id, conn=self._connection(), for_update=for_update)

    def record_manual_upload(self, credential_id, changes):
        return records.patch_row(records.CODEX_CREDENTIALS, credential_id, changes, conn=self._connection())

    def submit_sync(self, row, key):
        return submit_operation(
            conn=self._connection(), task_type="sub2api_sync", account_id=row["account_id"],
            email=row["email"], trigger=row["trigger"], source_id=key, idempotency_key=key,
            resource_family="openai_interactive", dispatch=False,
            data={"sync_job_id": row["id"], "generation": row["generation"]},
        )

    def validate_upload_execution(self, context):
        fence = context.execution_fence if context.account_id else None
        with self._connection().cursor() as cursor:
            if fence:
                operations.fence_execution(cursor, **fence)
            else:
                operations._remote_checkpoint_fence(cursor, context.run_id, execution_id=context.execution_id,
                                                    lease_token=None, require_lease=False)

    def restore_association(self, **values):
        from core.storage import sub2api
        return sub2api.restore_manual_association(self._connection(), **values)

    def queue_sync(self, backend, intents):
        from core.storage.sub2api_monitor_admission import queue_sync_many
        return queue_sync_many(self._connection(), backend, intents)

    def enqueue_due(self, backend, **values):
        from core.storage.sub2api_monitor_admission import enqueue_due_many
        return enqueue_due_many(backend, **values, conn=self._connection())

    def locked_accounts(self, account_ids):
        from core.storage.sub2api_monitor_admission import locked_accounts
        return locked_accounts(self._connection(), account_ids)

    def active_runs(self, account_ids):
        from core.storage.sub2api_monitor_admission import active_runs
        return active_runs(self._connection(), account_ids)

    def submit_reauth(self, specs):
        return bulk_submission.create_specs(specs, conn=self._connection())

    def project_reauth(self, results):
        from core.storage.codex import bulk_submission as codex
        return codex.project_queued(self._connection(), results)

    def save_repairs(self, backend, states):
        from core.storage.sub2api_monitor_admission import save_repairs
        return save_repairs(self._connection(), backend, states)


@contextmanager
def work_on(connection):
    work = Sub2ApiWork(connection)
    try:
        yield work
    finally:
        work._close()


@contextmanager
def upload_scope():
    with records.transaction() as connection, work_on(connection) as work:
        yield work


@contextmanager
def monitor_scope():
    from core.storage.sub2api_monitor_admission import submission_transaction
    with submission_transaction() as connection, work_on(connection) as work:
        yield work
