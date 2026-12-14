"""C2A 定向修复的有限受理工作单元。"""
from contextlib import contextmanager

from core.storage import c2a
from core.storage.operations import bulk_submission, common

ACTIVE_RUN_STATUSES = common._ACTIVE_RUN_STATUSES


class RepairSubmissionWork:
    def __init__(self, connection):
        self.__connection = connection

    def _connection(self):
        if self.__connection is None:
            raise RuntimeError("C2A 工作单元已离开事务范围")
        return self.__connection

    def _close(self):
        self.__connection = None

    def submission_facts(self, account_ids, source_ids, *, resource_family):
        return c2a.upload_submission_facts(self._connection(), account_ids, source_ids,
                                           resource_family=resource_family)

    def submit_repairs(self, specs):
        return bulk_submission.create_specs(specs, conn=self._connection())


@contextmanager
def repair_submission_scope():
    with c2a.upload_submission_transaction() as connection:
        work = RepairSubmissionWork(connection)
        try:
            yield work
        finally:
            work._close()
