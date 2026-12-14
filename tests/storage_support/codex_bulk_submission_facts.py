"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated



def mixed_submission_keeps_skipped_facts_and_partial_batch_status_facts(result):
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT skipped_count,queued_count,status "
            f"FROM {operations._table('operation_batches')} WHERE id=%s",
            (result["batch_id"],),
        )
        batch = cur.fetchone()
    return batch


def mixed_submission_keeps_skipped_facts_and_partial_batch_status_facts_2(result):
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT status,skipped_count,success_count,queued_count "
            f"FROM {operations._table('operation_batches')} WHERE id=%s",
            (result["batch_id"],),
        )
        batch = cur.fetchone()
    return batch


def refresh_durable_unknown_fence_blocks_without_local_marker_fixture(prior):
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operations._table('operation_tasks')} SET status='attention_required' WHERE id=%s", (prior["id"],))
        cur.execute(f"UPDATE {operations._table('operation_runs')} SET status='attention_required' WHERE id=%s", (prior["run"]["id"],))


def reused_refresh_keeps_original_batch_and_frozen_snapshot_fixture(queued):
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operations._table('operation_runs')} SET status='cancelled' WHERE id=%s", (queued["run_id"],))
        cur.execute(f"UPDATE {operations._table('operation_tasks')} SET status='cancelled' WHERE id=%s", (queued["task_id"],))
