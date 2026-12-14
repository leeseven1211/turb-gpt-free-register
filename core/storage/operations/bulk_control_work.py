"""控制取消回调仅持有同事务的 Run 取消能力。"""
from contextlib import contextmanager


class BulkControlWork:
    def __init__(self, connection):
        self.__connection = connection

    def _invalidate(self):
        self.__connection = None

    def cancel_run(self, run_id, *, reason):
        from core.storage.operations import store
        return store.request_run_cancel(run_id, reason=reason, conn=cancel_connection(self))


def cancel_connection(value):
    """只供存储取消入口兼容旧签名，不向业务层公开。"""
    if isinstance(value, BulkControlWork):
        if value._BulkControlWork__connection is None:
            raise RuntimeError("批次取消工作单元已退出")
        return value._BulkControlWork__connection
    return value


@contextmanager
def control_scope(connection):
    work = BulkControlWork(connection)
    try:
        yield work
    finally:
        work._invalidate()
