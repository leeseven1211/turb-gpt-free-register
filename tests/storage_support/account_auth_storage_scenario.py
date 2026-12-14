"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def _identity_count_database_1(fixture_schema):
    require_isolated(fixture_schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT count(*) AS n FROM "{fixture_schema}"."account_protocol_identities"')
        return int(cur.fetchone()["n"])
