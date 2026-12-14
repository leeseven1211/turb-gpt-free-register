"""任务中心整波重跑工作单元，保留父锁、账号锁和集合写入的原顺序。"""
from contextlib import contextmanager

from psycopg.errors import SerializationFailure as RetryWaveConflict

from core.storage import records
from core.storage.codex import bulk_submission as codex
from core.storage.email.bulk_mutations import _patch_many
from core.storage.email.collections import lock_keys
from core.storage.operations import common, bulk_retry_tasks, bulk_submission
from core.storage.operations import task_center_retry_reads as reads
from core.storage.operations import task_center_legacy_retry as legacy
from core.storage.operations import task_center_legacy_refresh as refresh
from core.storage.operations import sentinel_checks
from core.storage.registration import operation_sources, retry_followups


class RetryWork:
    def __init__(self, connection):
        self.__handle = connection

    @property
    def __connection(self):
        if self.__handle is None:
            raise RuntimeError("存储工作单元已退出")
        return self.__handle

    def _invalidate(self):
        self.__handle = None

    def read_sources(self, selected):
        return legacy.read_sources(self.__connection, selected)

    def read_accounts(self, ids):
        return reads.read_accounts(self.__connection, ids)

    def active_codex_runs(self, ids):
        return reads.active_codex_runs(self.__connection, ids)

    def retry_source_jobs(self, ids):
        return operation_sources.retry_source_jobs(self.__connection, ids)

    def lock_accounts(self, ids):
        return reads.lock_accounts(self.__connection, ids)

    def lock_retry_parents(self, selected, **kwargs):
        return bulk_retry_tasks.lock_retry_parents_many(self.__connection, selected, **kwargs)

    def prepare_retry_tasks(self, specs, **kwargs):
        return bulk_retry_tasks.prepare_retry_tasks_many(self.__connection, specs, **kwargs)

    def commit_retry_tasks(self, rows):
        return bulk_retry_tasks.commit_retry_tasks_many(self.__connection, rows)

    def retry_tasks(self, specs):
        return bulk_retry_tasks.retry_tasks_many(self.__connection, specs)

    def active_runs_by_resource(self, ids):
        return legacy.active_runs_by_resource(self.__connection, ids)

    def active_completion_registration(self, ids, emails):
        return operation_sources.active_completion_registration(self.__connection, ids, emails)

    def available_stage_accounts(self, stage, ids):
        return legacy.available_stage_accounts(self.__connection, stage, ids)

    def queue_stage(self, stage, specs):
        return legacy.queue_stage(self.__connection, stage, specs)

    def create_specs(self, specs):
        return bulk_submission.create_specs(specs, conn=self.__connection)

    def project_codex_accounts(self, patches):
        return _patch_many(self.__connection, records.ACCOUNTS, patches)

    def run_log_paths(self, ids):
        return legacy.run_log_paths(self.__connection, ids)

    def credentials(self, *, filenames):
        return codex.credentials(self.__connection, filenames=filenames)

    def credential_accounts(self, *, emails, for_update=False):
        return codex.accounts(self.__connection, emails=emails, for_update=for_update)

    def active_refresh_runs(self, ids, resource_family, statuses):
        return refresh.active_runs(self.__connection, ids, resource_family, statuses)

    def mark_credentials_deactivated(self, rows, now):
        # 原停用凭据同步尽力写回，保存点失败不污染整波事务。
        with self.__connection.transaction():
            return refresh.mark_credentials_deactivated(self.__connection, rows, now)

    def project_refresh_queued(self, values):
        return refresh.project_queued(self.__connection, values)

    def resolve_followup_context_task_ids(self, plans):
        return retry_followups.resolve_followup_context_task_ids(self.__connection, plans)

    def prelock_followup_sources(self, plans):
        return retry_followups.prelock_followup_sources(self.__connection, plans)

    def prepare_followups(self, plans, **kwargs):
        return retry_followups.prepare_followups(self.__connection, plans, **kwargs)

    def commit_followups(self, prepared, **kwargs):
        return retry_followups.commit_followups(self.__connection, prepared, **kwargs)

    def lock_sentinel_groups(self, groups):
        lock_keys(self.__connection, ['sentinel-maintenance:' + key for key in groups])

    def active_sentinel_checks(self, groups):
        return sentinel_checks.active_checks_many(self.__connection, groups)


def retry_work(value):
    """历史 conn 参数仅在此存储入口转换，不向业务返回原连接。"""
    return value if isinstance(value, RetryWork) else RetryWork(value)


@contextmanager
def retry_scope():
    with common._connect() as connection:
        work = RetryWork(connection)
        try:
            yield work
        finally:
            work._invalidate()


@contextmanager
def legacy_refresh_scope():
    records.init()
    from core.storage.operations import schema
    schema.init_operation_schema()
    with records.transaction() as connection:
        work = RetryWork(connection)
        try:
            yield work
        finally:
            work._invalidate()
