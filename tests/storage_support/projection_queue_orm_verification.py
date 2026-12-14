"""持久投影队列的独立过期建数与双事务锁验证。"""

from core.storage.operations import common, projection_queue
from tests.storage_support.isolation import require_isolated


def expire_running_queue(queue_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_projection_queue')} "
            "SET started_at=now()-interval '16 minutes' WHERE id=%s",
            (queue_id,),
        )


def claim_while_first_transaction_holds_queue():
    """第一个 ORM 会话已退出，队列行锁仍须归外层连接。"""
    require_isolated()
    with common._connect() as first, first.cursor() as first_cursor:
        claimed = projection_queue._claim_projection_cur(first_cursor, worker_id='first-owner')
        with common._connect() as second, second.cursor() as second_cursor:
            second_cursor.execute("SET LOCAL statement_timeout='1500ms'")
            skipped = projection_queue._claim_projection_cur(second_cursor, worker_id='second-owner')
        return claimed, skipped
