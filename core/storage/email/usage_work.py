"""使用证据事务仅公开固定归属读取、地址锁和证据写入。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.email import butler_usage_queue as queue


class UsageWork:
    def __init__(self, connection):
        self.__current = connection

    @property
    def __connection(self):
        if self.__current is None:
            raise RuntimeError('email_work_scope_closed')
        return self.__current

    def close(self):
        self.__current = None

    def read_allocation(self, address):
        return queue.read_allocation(address, conn=self.__connection)

    def read_profile(self, profile_id):
        return queue.read_profile(profile_id, conn=self.__connection)

    def read_profile_by_key(self, key):
        return queue.read_profile_by_key(key, conn=self.__connection)

    def read_legacy_hme_intent(self, address):
        return queue.read_legacy_hme_intent(address, conn=self.__connection)

    def lock_address(self, address):
        with self.__connection.cursor() as cursor:
            queue.lock_address(cursor, address)

    def has_success(self, address):
        with self.__connection.cursor() as cursor:
            return queue.has_success(address, cursor=cursor)

    def persist_evidence(self, event):
        with self.__connection.cursor() as cursor:
            return queue.persist_evidence(event, cursor=cursor)

    def lock_legacy_allocation(self, address, source):
        with self.__connection.cursor() as cursor:
            return queue.lock_legacy_allocation(address, source, cursor=cursor)

    def patch_legacy_allocation(self, row_id, changes):
        return queue.patch_legacy_allocation(row_id, changes, conn=self.__connection)


def has_success(email, *, cursor=None):
    with usage_scope(cursor=cursor) as work:
        return work.has_success(email)


@contextmanager
def usage_scope(*, cursor=None):
    if isinstance(cursor, UsageWork):
        yield cursor
    elif cursor is not None:
        work = UsageWork(cursor.connection)
        try:
            yield work
        finally:
            work.close()
    else:
        with records.transaction() as connection:
            work = UsageWork(connection)
            try:
                yield work
            finally:
                work.close()


def initialize():
    records.init()
