"""受管批量执行适配器的有限工作单元，不暴露连接或任意表能力。"""
from contextlib import contextmanager

from core.storage import records
from core.storage.operations import bulk_execution, bulk_preflight, bulk_retry_native, store


class BulkExecutionWork:
    def __init__(self, connection, *, read_only=False):
        self.__handle = connection
        self.__read_only = read_only

    @property
    def __connection(self):
        if self.__handle is None:
            raise RuntimeError('批量执行工作单元已退出')
        return self.__handle

    def _invalidate(self):
        self.__handle = None

    def __require_write(self):
        if self.__read_only:
            raise RuntimeError('只读批量预检不能写入')

    def execution_facts(self, ids, **kwargs):
        return bulk_preflight.execution_facts(self.__connection, ids, **kwargs)

    def plan_preflight(self, targets, *, settings):
        return bulk_preflight.prepare_plan_check(targets, settings=settings, conn=self.__connection)

    def plan_preflight_receipts(self, targets, *, settings):
        return bulk_preflight.plan_check_receipts(targets, settings=settings, conn=self.__connection)

    def claim_stage(self, key, ids, *, queued_at, retry=False):
        self.__require_write()
        if key == 'token_refresh':
            from core.storage.accounts import liveness_submission
            return liveness_submission.claim_many(self.__connection, ids, queued_at=queued_at, retry=retry)
        from core.storage.accounts import plan_submission
        return plan_submission.claim_many(self.__connection, ids, queued_at=queued_at, retry=retry)

    def claim_retry_stage(self, key, account_id, *, queued_at):
        self.__require_write()
        if key == 'token_refresh':
            from core.storage.accounts import liveness_submission
            return liveness_submission.claim_retry_fallback(self.__connection, account_id, queued_at=queued_at)
        from core.storage.accounts import plan_submission
        return plan_submission.claim_retry_fallback(self.__connection, account_id, queued_at=queued_at)

    def restore_retry_marker(self, key, account_id, *, queued_at, submitted_at):
        self.__require_write()
        if key == 'token_refresh':
            from core.storage.accounts import liveness_submission
            return liveness_submission.restore_retry_marker(self.__connection, account_id,
                queued_at=queued_at, submitted_at=submitted_at)
        from core.storage.accounts import plan_submission
        return plan_submission.restore_retry_marker(self.__connection, account_id,
            queued_at=queued_at, submitted_at=submitted_at)

    @contextmanager
    def retry_item(self):
        self.__require_write()
        with self.__connection.transaction():
            yield

    def retry_runtime_task(self, task_id, **kwargs):
        self.__require_write()
        return store.retry_runtime_task(task_id, **kwargs, conn=self.__connection)

    def project_codex_retry(self, account_id, changes):
        self.__require_write()
        records.patch_row(records.ACCOUNTS, account_id, changes=changes, conn=self.__connection)

    def create_runtime_tasks(self, specs):
        self.__require_write()
        return store.create_runtime_tasks_many(specs, conn=self.__connection)

    def project_codex_queued(self, changes, now):
        self.__require_write()
        return bulk_execution.project_codex_queued(self.__connection, changes, now)

    def retry_native(self, specs, *, operation_key, stage=False):
        self.__require_write()
        def claim(_connection, ids, *, queued_at):
            return self.claim_stage(operation_key, ids, queued_at=queued_at, retry=True)
        return bulk_retry_native.retry_native_many(self.__connection, specs,
            operation_key=operation_key, claim_stage=claim if stage else None)


def execution_work(value):
    return value if isinstance(value, BulkExecutionWork) else BulkExecutionWork(value)


@contextmanager
def execution_scope(connection, *, read_only=False):
    work = BulkExecutionWork(connection, read_only=read_only)
    try:
        yield work
    finally:
        work._invalidate()
