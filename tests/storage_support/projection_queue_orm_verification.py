"""持久投影队列的独立过期建数与双事务锁验证。"""

from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from time import monotonic, sleep

from core.storage.operations import common, permits, projection_queue, schema
from tests.storage_support.isolation import require_isolated


def expire_running_queue(queue_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_projection_queue')} "
            "SET started_at=now()-interval '16 minutes' WHERE id=%s",
            (queue_id,),
        )


def legacy_running_queue(queue_id):
    """旧记录可能没有领取时间，只能从最后更新时间推断过期。"""
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_projection_queue')} "
                     "SET started_at=NULL,updated_at=now()-interval '16 minutes' WHERE id=%s", (queue_id,))


def claim_while_expired_row_is_locked(queue_id):
    require_isolated()
    with common._connect() as owner:
        owner.execute(f"SELECT id FROM {common._table('operation_projection_queue')} WHERE id=%s FOR UPDATE",
                      (queue_id,))
        with common._connect() as contender, contender.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout='1500ms'")
            return projection_queue._claim_projection_cur(cur, worker_id="contender")


def finish_stage_while_queue_locked(claimed):
    """真实队列写者持锁时，末尾检查须立即报告冲突，不能阻塞到超时。"""
    from psycopg.errors import LockNotAvailable

    require_isolated()
    with common._connect() as owner:
        owner.execute(f"SELECT id FROM {common._table('operation_projection_queue')} WHERE id=%s FOR UPDATE",
                      (claimed["id"],))
        try:
            with common._connect() as contender, contender.cursor() as cur:
                cur.execute("SET LOCAL statement_timeout='1500ms'")
                return projection_queue._fence_projection_claim(cur, claimed)
        except LockNotAvailable:
            return "busy"


def stage_locks_before_commit(claimed):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        if not projection_queue._fence_projection_claim(cur, claimed):
            return None
        with common._connect() as observer:
            queue = observer.execute(f"SELECT id FROM {common._table('operation_projection_queue')} "
                                     "WHERE id=%s FOR UPDATE SKIP LOCKED", (claimed["id"],)).fetchone()
            batch = observer.execute(f"SELECT id FROM {common._table('operation_batches')} "
                                     "WHERE id=%s FOR UPDATE SKIP LOCKED", (claimed["batch_id"],)).fetchone()
            return queue is None, batch is None


def claim_due_stage(queue_id):
    """隔离提交校验场景与应用时钟的偏差，初次领取在数据库时钟上明确到期。"""
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_projection_queue')} "
                     "SET available_at=clock_timestamp()-interval '1 second' WHERE id=%s AND status='queued'",
                     (queue_id,))
    return projection_queue.claim_projection(worker_id="long-stage")


def stage_lease_expires_mid_transaction(claimed):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_projection_queue')} "
                    "SET started_at=now()-interval '15 minutes'+interval '20 milliseconds' WHERE id=%s",
                    (claimed["id"],))
        sleep(0.04)
        return projection_queue._fence_projection_claim(cur, claimed)


def claim_while_first_transaction_holds_queue():
    """第一个 ORM 会话已退出，队列行锁仍须归外层连接。"""
    require_isolated()
    with common._connect() as first, first.cursor() as first_cursor:
        claimed = projection_queue._claim_projection_cur(first_cursor, worker_id='first-owner')
        with common._connect() as second, second.cursor() as second_cursor:
            second_cursor.execute("SET LOCAL statement_timeout='1500ms'")
            skipped = projection_queue._claim_projection_cur(second_cursor, worker_id='second-owner')
        return claimed, skipped


def reassign_worker(queue_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_projection_queue')} SET worker_id='new-owner' WHERE id=%s",
                     (queue_id,))


def enqueue_parent_completion(batch_id):
    from core.storage.operations.bulk_retry_registration import _enqueue_projections

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        _enqueue_projections(cur, [{"resolved_batch_id": batch_id, "id": 1}])


def upgrade_v6_queue(queue_id):
    """保留 v6 已有的领取次数，模拟未触发强制检查的普通冷启动。"""
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"ALTER TABLE {common._table('operation_projection_queue')} DROP COLUMN IF EXISTS consecutive_failures")
        conn.execute(f"ALTER TABLE {common._table('operation_projection_queue')} DROP COLUMN IF EXISTS dirty_requested_at")
        conn.execute(f"ALTER TABLE {common._table('operation_projection_queue')} DROP COLUMN IF EXISTS source_version")
        conn.execute(f"DELETE FROM {common._table('operation_schema_migrations')} WHERE version >= 7")
        conn.execute(f"UPDATE {common._table('operation_projection_queue')} SET attempts=1022 WHERE id=%s", (queue_id,))
    schema._ensure_operation_schema(permits._settlement_domain().domain_id)


def concurrent_first_enqueue(batch_id):
    """同步写者已持有 Batch，观察另一连接实际阻塞后再让同步写者入队。"""
    require_isolated()
    worker_pid = Queue()

    def enqueue():
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout='6s'")
            worker_pid.put(conn.info.backend_pid)
            return projection_queue._enqueue_batch_projection_cur(cur, batch_id, reason="concurrent")

    with ThreadPoolExecutor(max_workers=1) as pool:
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout='6s'")
            projection_queue._lock_existing_projection_queue(cur, batch_id)
            cur.execute(f"SELECT id FROM {common._table('operation_batches')} WHERE id=%s FOR NO KEY UPDATE", (batch_id,))
            other = pool.submit(enqueue)
            pid = worker_pid.get(timeout=3)
            deadline = monotonic() + 3
            while monotonic() < deadline:
                cur.execute("SELECT %s=ANY(pg_blocking_pids(%s)) AS blocked", (conn.info.backend_pid, pid))
                if cur.fetchone()["blocked"]:
                    break
                sleep(0.01)
            else:
                raise AssertionError("并发写者没有等待同步事务持有的锁")
            first = projection_queue._enqueue_batch_projection_cur(cur, batch_id, reason="sync")
        return first, other.result(timeout=6)
