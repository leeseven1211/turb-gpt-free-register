"""注册任务只在本地事务追加汇总请求。消费者按批合并，沿用队列重试和代次。"""
from sqlalchemy import delete, insert, select

from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_commands import operation_session
from core.storage.orm.operation_entities import OperationBatch as Batch
from core.storage.orm.projection_entities import OperationProjectionQueue as Queue, OperationProjectionRequest as Request

_LIMIT = 500


def request_refresh(cur, *, batch_id, task_id, job_id, source_version):
    """仅限已锁住 Task 并确认当前归属和既有队列锚点的同批写者。"""
    with operation_session(cur.connection) as session:
        session.execute(insert(Request).values(
            batch_id=batch_id, task_id=task_id, job_id=job_id, source_version=source_version,
        ))


def merge_requests(cur):
    """每次只锁一个批次。并发新请求或较早分配但刚提交的主键留给下轮。"""
    from core.storage.operations.projection_queue import _enqueue_batch_projection_cur

    # 请求行只追加。Queue 是消费者之间的互斥点，忙碌的批次不会挡住后面的批次。
    target = orm.execute_rows(cur, select(
        Queue.batch_id,
    ).select_from(Queue).join(Request, Request.batch_id == Queue.batch_id).join(
        Batch, Batch.id == Queue.batch_id,
    ).order_by(Request.id).limit(1).with_for_update(of=[Queue, Batch], skip_locked=True))
    if not target:
        return 0
    row = target[0]
    batch_id = row['batch_id']
    items = orm.rows(cur, Request, Request.batch_id == batch_id, order=(Request.id,), limit=_LIMIT)
    if not items:
        return 0
    newest = max(items, key=lambda item: (item['source_version'] or 0, item['id']))
    _enqueue_batch_projection_cur(
        cur, batch_id, reason='registration_job_updated', source_system='registration_jobs',
        source_id=str(newest['job_id']),
        source_version=newest['source_version'], requested_at=min(item['requested_at'] for item in items),
    )
    with operation_session(cur.connection) as session:
        session.execute(delete(Request).where(Request.id.in_([item['id'] for item in items])),
                        execution_options={'synchronize_session': False})
    return len(items)
