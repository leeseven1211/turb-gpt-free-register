"""任务只读查询共用的连接与结构检查。"""
from __future__ import annotations

from core.storage.task_query_context import task_read_connection
from core.storage.operations import common as _common, schema as _schema


def _task_read_connection():
    return task_read_connection(_common._connect, _schema.init_operation_schema)
