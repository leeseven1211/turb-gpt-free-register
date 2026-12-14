"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def selection_count():
    require_isolated()
    selections = postgres.qualified("operation_selections")
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {selections}")
        return cur.fetchone()[0]
