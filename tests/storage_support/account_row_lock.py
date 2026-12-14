"""账号并发用例的固定行锁与阻塞观察，不向测试暴露连接。"""
from contextlib import contextmanager
import time

from core.storage import records
from tests.storage_support.isolation import require_isolated


class _AccountLock:
    def __init__(self, connection, account_id, blocker_pid):
        self._connection = connection
        self._account_id = account_id
        self._blocker_pid = blocker_pid

    def wait_for_contender(self, timeout=8):
        require_isolated()
        with records._connect() as observer, observer.cursor() as poll:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                poll.execute(
                    "SELECT count(*) AS n FROM pg_stat_activity "
                    "WHERE datname=current_database() AND %s=ANY(pg_blocking_pids(pid))",
                    (self._blocker_pid,),
                )
                if poll.fetchone()["n"]:
                    return True
                time.sleep(0.01)
        return False

    def update_account(self, changes):
        require_isolated()
        return records.patch_row(records.ACCOUNTS, self._account_id, changes, conn=self._connection)


@contextmanager
def locked_account(account_id, *, read_record=False):
    require_isolated()
    with records.transaction() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT pg_backend_pid() AS pid")
        blocker_pid = cursor.fetchone()["pid"]
        if read_record:
            records.get_row(records.ACCOUNTS, account_id, conn=connection, for_update=True)
        else:
            cursor.execute(
                f"SELECT id FROM {records._qualified(records.ACCOUNTS)} WHERE id=%s FOR UPDATE",
                (account_id,),
            )
        yield _AccountLock(connection, account_id, blocker_pid)
