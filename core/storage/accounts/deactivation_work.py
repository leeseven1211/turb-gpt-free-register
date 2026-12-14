"""封号邮件受理与中断恢复的有限工作单元。"""
from contextlib import contextmanager

from core.storage import records
from core.storage.accounts import deactivation_mail
from core.storage.accounts.bulk_submission import SubmissionBatch, _submission_transaction


class DeactivationBatch(SubmissionBatch):
    __slots__ = ()

    def lock_submission_targets(self, account_ids):
        return deactivation_mail.lock_submission_targets(account_ids, conn=self._connection())

    def load_many(self, account_ids):
        return deactivation_mail.load_many(account_ids, conn=self._connection())

    def submission_runs(self, lock_ids, source_ids, *, first_run):
        return deactivation_mail.submission_runs(lock_ids, source_ids,
            first_run=first_run, conn=self._connection())

    def update_many(self, results, *, accounts):
        return deactivation_mail.update_many(results, accounts=accounts, conn=self._connection())


@contextmanager
def submission_scope():
    """与原受理一致：先初始化仓储，退出成功才提交。"""
    with _submission_transaction() as conn:
        batch = DeactivationBatch(conn)
        try:
            yield batch
        finally:
            batch._close()


@contextmanager
def recovery_scope():
    """中断恢复继续以每个分块为独立事务。"""
    with records.transaction() as conn:
        batch = DeactivationBatch(conn)
        try:
            yield batch
        finally:
            batch._close()
