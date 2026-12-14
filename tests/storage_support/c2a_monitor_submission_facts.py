"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from core.storage.operations import common
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated



def tasks_facts():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_tasks')} ORDER BY id")
        return [dict(row) for row in cur.fetchall()]
