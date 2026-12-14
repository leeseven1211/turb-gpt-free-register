"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def mixed_submission_keeps_skipped_facts_and_partial_batch_status_database_7(result):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT status,skipped_count,success_count,queued_count "
            f"FROM {common._table('operation_batches')} WHERE id=%s",
            (result["batch_id"],),
        )
        batch = cur.fetchone()
    return batch
