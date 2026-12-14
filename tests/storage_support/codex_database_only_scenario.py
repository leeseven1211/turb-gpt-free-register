"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def assert_no_collection_copies_database_1():
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {postgres_store.qualified('app_collections')}")
        observed_1 = (cur.fetchone()[0], 0, 'Codex 操作不得生成全量集合副本')
    return observed_1
