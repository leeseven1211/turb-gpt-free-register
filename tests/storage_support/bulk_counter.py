"""批量回执用例的同事务计数器仓储，仅用于合成隔离库。"""
from core.storage.operations.bulk_work import _connection
from core.storage.operations import store as operation


def increment(work, chunk):
    with _connection(work).cursor() as cur:
        cur.execute(f"INSERT INTO {operation._table('test_bulk_counters')} (id,value) "
            "SELECT value,1 FROM unnest(%s::bigint[]) value "
            "ON CONFLICT(id) DO UPDATE SET value=test_bulk_counters.value+1", (list(chunk),))
