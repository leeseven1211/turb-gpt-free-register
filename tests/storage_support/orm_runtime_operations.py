"""运行实体集合提交的连接及语句次数观测。"""
from core import operation_task_store
from core.storage import postgres
from tests.storage_support.orm_rows import mapped_operations, query_count


def batch_collection_submission(specifications):
    with mapped_operations() as observed, query_count() as queries, postgres.connect() as connection:
        first = operation_task_store.create_runtime_tasks_many(specifications, conn=connection)
        create_count = queries.count
        again = operation_task_store.create_runtime_tasks_many(specifications, conn=connection)
        return first, again, create_count, queries.count, observed
