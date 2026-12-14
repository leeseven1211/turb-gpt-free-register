"""本地服务事实和退租的事务边界及固定领域能力。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.email import butler_service_queue as queue


class ServiceFactWork:
    def __init__(self, connection):
        self.__current = connection

    @property
    def __connection(self):
        if self.__current is None:
            raise RuntimeError('email_work_scope_closed')
        return self.__current

    def close(self):
        self.__current = None

    def events_by_key(self, keys):
        return queue.events_by_key(keys, conn=self.__connection)

    def event_by_key(self, key):
        return queue.event_by_key(key, conn=self.__connection)

    def insert_events(self, payloads):
        return queue.insert_events(payloads, conn=self.__connection)

    def insert_event(self, payload):
        return queue.insert_event(payload, conn=self.__connection)

    def patch_pool_rows(self, source, patches):
        return queue.patch_pool_rows(source, patches, conn=self.__connection)

    def patch_pool_row(self, source, pool_id, changes):
        return queue.patch_pool_row(source, pool_id, changes, conn=self.__connection)

    def publish_registered_many(self, source, rows):
        from core.storage.email.local_imports import publish_registered_many
        return publish_registered_many(source, rows, conn=self.__connection)

    def import_registered_account(self, row, source):
        from core.storage.email.pool_repository import import_registered_email_accounts
        return import_registered_email_accounts([row], source, _service_fact_confirmed=True,
                                                _conn=self.__connection)

    def registered_account(self, address):
        return queue.registered_account(address, conn=self.__connection)

    def read_fixed_profile(self, profile_id):
        return queue.read_fixed_profile(profile_id, conn=self.__connection)

    def read_fixed_profiles(self, profile_ids):
        return queue.read_fixed_profiles(profile_ids, conn=self.__connection)

    def return_block_reason(self, address, *, pool, account_id, unused_inventory):
        from core.storage.email.deletion import lease_return_block_reason
        return lease_return_block_reason(address, pool=pool, account_id=account_id,
            unused_inventory=unused_inventory, conn=self.__connection)

    def deletion_snapshot(self, targets):
        from core.storage.email.deletion_snapshot import load_snapshot
        return load_snapshot(targets, conn=self.__connection)

    def pending_count(self, source, addresses):
        with self.__connection.cursor() as cursor:
            return queue.pending_count(source, addresses, cur=cursor)

    def lock_finish_target(self, event):
        with self.__connection.cursor() as cursor:
            return queue.lock_finish_target(event, conn=self.__connection, cur=cursor)

    def finish_event(self, event, state, error, status_code, *, delivered):
        return queue.finish_event(event, state, error, status_code,
                                  delivered=delivered, conn=self.__connection)

    def lock_return_pool(self, event):
        return queue.lock_return_pool(event, conn=self.__connection)


def publication_work(connection):
    """旧存储回调允许传原事务，新业务只接收受限工作单元。"""
    return connection if isinstance(connection, ServiceFactWork) else ServiceFactWork(connection)


@contextmanager
def service_fact_scope():
    with records.transaction() as connection:
        work = ServiceFactWork(connection)
        try:
            yield work
        finally:
            work.close()


def initialize():
    records.init()
