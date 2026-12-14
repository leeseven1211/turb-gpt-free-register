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
