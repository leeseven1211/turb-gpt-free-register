"""投影 ORM 用例的隔离合成批次及事务收口。"""
from core.storage.operations import common, projection
from core.storage.orm.operation_entities import OperationTask as Task
from core.storage.operations import projection_orm as orm


def create_batch_for_task(task_id):
    with common._connect() as connection, connection.cursor() as cursor:
        batch_id = projection._upsert_batch(cursor, source_system='synthetic', source_id='orm',
            batch_type='account_action', title='合成批次', requested_count=1,
            created_by='test', created_at=common._now())
        orm.change(cursor, Task, {'batch_id': batch_id}, Task.id == task_id)
        return batch_id


def complete(batch_id, queue_id):
    return projection._complete_projection(batch_id, queue_id)
