"""退役生成请求的同事务恢复查询。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.email import allocation_reads


class GenerationWork:
    def __init__(self, connection):
        self.__current = connection

    @property
    def __connection(self):
        if self.__current is None:
            raise RuntimeError('email_work_scope_closed')
        return self.__current

    def close(self):
        self.__current = None

    def request(self, request_id):
        return allocation_reads.read_generation_request(request_id, conn=self.__connection)

    def legacy_allocations(self, request_id):
        return allocation_reads.read_legacy_generation_allocations(request_id, conn=self.__connection)


@contextmanager
def generation_scope(request_id):
    with records.transaction() as connection:
        records.advisory_xact_lock(connection, 'email-address-generation-request:' + request_id)
        work = GenerationWork(connection)
        try:
            yield work
        finally:
            work.close()
