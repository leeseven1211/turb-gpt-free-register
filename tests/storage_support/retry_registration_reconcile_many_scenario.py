"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def projection_writer_database_1(batch, queued, reconcile_started):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_projection_queue')} WHERE batch_id=%s FOR UPDATE",
                    (batch["id"],))
        queued.set()
        if not reconcile_started.wait(10):
            raise RuntimeError("reconciler did not reach queue")
        cur.execute(f"SELECT id FROM {store._table('operation_batches')} WHERE id=%s FOR UPDATE",
                    (batch["id"],))
        cur.execute(f"""UPDATE {store._table('operation_projection_queue')}
            SET status='running',worker_id='isolated-writer' WHERE batch_id=%s""", (batch["id"],))


def concurrent_batch_member_database_1(batch, foreign_key_locked, queue_locked):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        # 与并发INSERT operation_runs(batch_id)产生的FK锁相同。
        cur.execute(f"SELECT id FROM {store._table('operation_batches')} WHERE id=%s FOR KEY SHARE",
                    (batch["id"],))
        foreign_key_locked.set()
        if not queue_locked.wait(10):
            raise RuntimeError("reconciler did not acquire projection queue")
        cur.execute(f"SELECT id FROM {store._table('operation_projection_queue')} WHERE batch_id=%s FOR UPDATE",
                    (batch["id"],))


def concurrent_legacy_refresh_database_1(advisory_locked, batch, enqueue_ready):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (batch["id"],))
        advisory_locked.set()
        if not enqueue_ready.wait(10):
            raise RuntimeError("reconciler did not reach batch lock")
        cur.execute(f"SELECT id FROM {store._table('operation_batches')} WHERE id=%s FOR NO KEY UPDATE",
                    (batch["id"],))
