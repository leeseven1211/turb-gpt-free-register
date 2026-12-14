"""账号测试跨领域原子操作的有限事务夹具。"""
from contextlib import contextmanager

from core import db
from core.storage import postgres, records
from core.storage.accounts import protocol_sessions
from tests.storage_support.isolation import require_isolated


class _AccountTransaction:
    def __init__(self, connection):
        self._connection = connection

    def save_protocol_session(self, account_id, email, payload):
        return protocol_sessions.save_session(account_id, email, payload, conn=self._connection)

    def update_plan_check(self, account_id, result):
        return db.update_account_plan_check(acc_id=account_id, result=result, conn=self._connection)

    def update_note(self, account_id, note):
        return records.patch_row(records.ACCOUNTS, account_id, {"note": note}, conn=self._connection)

    def account_snapshot(self, account_id):
        return records.get_row(records.ACCOUNTS, account_id, conn=self._connection)

    def persist_captured_snapshot(self, account_id, email, payload):
        from core.accounts.device_capture import persist_captured_snapshot

        return persist_captured_snapshot(account_id, email, payload, conn=self._connection)


@contextmanager
def record_transaction():
    require_isolated()
    with records.transaction() as connection:
        yield _AccountTransaction(connection)


@contextmanager
def protocol_transaction():
    require_isolated()
    with postgres.connect() as connection:
        yield _AccountTransaction(connection)


def fail_snapshot_sql(*_args, conn, **_kwargs):
    conn.execute("SELECT nonexistent_snapshot_column")
