"""诊断清单 ORM 用例固定游标能力，保留外层保存点与回滚语义。"""
from contextlib import contextmanager
from core.storage.operations import common, diagnostic_manifests
from tests.storage_support.isolation import require_isolated


class _ManifestWork:
    def __init__(self, connection, cursor):
        self._connection = connection
        self._cursor = cursor

    @contextmanager
    def savepoint(self):
        with self._connection.transaction():
            yield

    def save(self, payload):
        return diagnostic_manifests.save_cur(self._cursor, payload)

    def attach(self, identity, *, command_id, task_id):
        return diagnostic_manifests.attach_cur(self._cursor, identity, command_id=command_id, task_id=task_id)

    def get(self, identity):
        return diagnostic_manifests.get_cur(self._cursor, identity)

    def find(self, batch_key):
        return diagnostic_manifests.find_cur(self._cursor, batch_key)


@contextmanager
def manifest_transaction():
    require_isolated()
    with common._connect() as connection, connection.cursor() as cursor:
        yield _ManifestWork(connection, cursor)


def link_batch_item(*, batch_id, task_id, run_id):
    require_isolated()
    from tests.storage_support.orm_operation_reads import link_batch_item as link
    with common._connect() as connection:
        return link(connection, batch_id=batch_id, task_id=task_id, run_id=run_id)
