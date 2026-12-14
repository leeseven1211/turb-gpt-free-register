"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as postgres_store, records as record_store
from tests.storage_support.isolation import require_isolated


def mark_exported_then_rollback(names):
    require_isolated()
    from core.storage.codex import bulk_mutations

    with record_store.transaction() as conn:
        bulk_mutations.mark_exported_many(names, conn=conn)
        with conn.cursor() as cur:
            cur.execute(f"SELECT exported_count FROM {postgres_store.qualified('codex_credentials')} ORDER BY filename")
            observed = [row["exported_count"] for row in cur.fetchall()]
        conn.rollback()
    return observed
