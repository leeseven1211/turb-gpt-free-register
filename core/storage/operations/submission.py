"""持久任务受理的存储边界，保存点与冲突查询共用原连接。"""
from contextlib import contextmanager, nullcontext

from core.storage.operations import common, store


class SubmissionWork:
    def __init__(self, connection=None):
        self.__handle = connection
        self.__closed = False

    @property
    def __connection(self):
        if self.__closed:
            raise RuntimeError("任务受理工作单元已退出")
        return self.__handle

    def _invalidate(self):
        self.__closed = True
        self.__handle = None

    def create_runtime_task(self, **kwargs):
        with self.__connection.transaction() if self.__connection is not None else nullcontext():
            return store.create_runtime_task(**kwargs,
                **({'conn': self.__connection} if self.__connection is not None else {}))

    def active_run_for_account(self, account_id, resource_family):
        return store.active_run_for_account(account_id, resource_family,
            **({'conn': self.__connection} if self.__connection is not None else {}))

    def retry_runtime_task(self, task_id, **kwargs):
        from core.storage.operations import runtime
        return runtime.retry_runtime_task(task_id, **kwargs, conn=self.__connection)

    def submit_operation(self, **kwargs):
        """供其他存储领域组合旧公开回执，业务层不会接触原连接。"""
        from core.operations import task_gateway
        return task_gateway.submit_durable_operation(**kwargs, conn=self)


def submission_work(value):
    return value if isinstance(value, SubmissionWork) else SubmissionWork(value)


@contextmanager
def submission_scope():
    with common._connect() as connection:
        work = SubmissionWork(connection)
        try:
            yield work
        finally:
            work._invalidate()


def submit_operation(*, conn, **kwargs):
    work = submission_work(conn)
    try:
        return work.submit_operation(**kwargs)
    finally:
        if work is not conn:
            work._invalidate()
