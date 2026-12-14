"""批量命令受理和分块回调的有限领域能力。"""
from contextlib import contextmanager

from core.storage.operations import common, bulk_mutations as commands
from core.storage.operations.submission import SubmissionWork


class MutationSubmission:
    def __init__(self, connection):
        self.__handle = connection

    @property
    def __connection(self):
        if self.__handle is None:
            raise RuntimeError("批量受理工作单元已退出")
        return self.__handle

    def _invalidate(self):
        self.__handle = None

    def create_command(self, **kwargs):
        return commands.create_command(**kwargs, conn=self.__connection)

    def attach_task(self, command_id, task_id):
        return commands.attach_task(command_id, task_id, conn=self.__connection)

    def freeze_termination(self, command_id, targets):
        from core.storage.operations import bulk_terminate
        return bulk_terminate.freeze(command_id, targets, conn=self.__connection)

    def submit_operation(self, **kwargs):
        return SubmissionWork(self.__connection).submit_operation(**kwargs)


class BulkChunk:
    def __init__(self, connection):
        self.__connection = connection
        self.__diagnostics = None

    def _invalidate(self):
        self.__connection = None
        if self.__diagnostics is not None:
            self.__diagnostics._invalidate()

    @property
    def diagnostics(self):
        from core.storage.operations.diagnostic_work import DiagnosticWork
        if self.__connection is None:
            raise RuntimeError("批量工作单元已退出")
        if self.__diagnostics is None:
            self.__diagnostics = DiagnosticWork(self.__connection)
        return self.__diagnostics


def _connection(value):
    """只供存储域入口兼容旧原连接与新受限块。"""
    if isinstance(value, BulkChunk):
        if value._BulkChunk__connection is None:
            raise RuntimeError("批量工作单元已退出")
        return value._BulkChunk__connection
    return value


def mutation_work(value):
    return value if isinstance(value, MutationSubmission) else MutationSubmission(value)


@contextmanager
def mutation_scope():
    with common._connect() as connection:
        work = MutationSubmission(connection)
        try:
            yield work
        finally:
            work._invalidate()


def execute_chunk(*args, apply_chunk, **kwargs):
    def apply(chunk, parameters, *, conn):
        work = BulkChunk(conn)
        try:
            return apply_chunk(chunk, parameters, conn=work)
        finally:
            work._invalidate()
    return commands.execute_chunk(*args, apply_chunk=apply, **kwargs)
