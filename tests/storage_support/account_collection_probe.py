"""账号集合流程的固定 SQL 计数与停用邮件调用者事务。"""
from contextlib import contextmanager

from core.storage import records
from core.storage.accounts import deactivation_mail
from core.storage.operations import common
from tests.storage_support.email_secret_reads import _CursorCounter
from tests.storage_support.isolation import require_isolated


class OperationQueryCapture:
    def __init__(self, statements):
        self._connect = common._connect
        self._statements = statements

    @contextmanager
    def connection(self):
        require_isolated()
        with self._connect() as connection:
            yield _CursorCounter(connection, self._statements)


def update_mail_many(updates, queries):
    require_isolated()
    with records.transaction() as connection:
        return deactivation_mail.update_many(updates, conn=_CursorCounter(connection, queries))
