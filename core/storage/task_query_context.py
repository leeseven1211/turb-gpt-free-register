"""任务读取连接的内部适配；历史上下文入口复用公开对象。"""
from core.storage.task_queries import (
    MISSING_SCHEMA_ERRORS as MISSING_SCHEMA_ERRORS,
    TaskSchemaUnavailable as TaskSchemaUnavailable,
    readonly_task_query as readonly_task_query,
    task_query as task_query,
)


def task_read_connection(connect, initialize):
    if not readonly_task_query():
        initialize()
    return connect()
