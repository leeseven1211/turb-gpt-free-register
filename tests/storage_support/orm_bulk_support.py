"""批量 ORM 合成数据与独立持久化事实，仅允许隔离测试。"""

from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated


def command_count(request_key):
    require_isolated()
    with common.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT count(*) AS n FROM {common.table('operation_bulk_mutation_commands')} "
            "WHERE request_key_hash=%s",
            (request_key,),
        )
        return cursor.fetchone()["n"]


def raw_selection(identity):
    require_isolated()
    with common.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"SELECT * FROM {common.table('operation_selections')} WHERE id=%s", (identity,))
        return cursor.fetchone()



def prime_selection_mapping():
    require_isolated()
    from core.storage.orm.runtime_access import first
    from core.storage.orm.operation_bulk_models import OperationSelection
    from sqlalchemy import select
    with common.connect() as connection:
        first(connection, select(OperationSelection.id).limit(1))


class _CommandWork:
    def __init__(self, connection):
        self._connection = connection

    def create_command(self, **args):
        from core.storage.operations import bulk_mutations
        return bulk_mutations.create_command(conn=self._connection, **args)

    def get_command(self, identity):
        from core.storage.operations import bulk_mutations
        return bulk_mutations.get_command(identity, conn=self._connection)


from contextlib import contextmanager


@contextmanager
def command_transaction():
    require_isolated()
    with common.connect() as connection:
        yield _CommandWork(connection)
