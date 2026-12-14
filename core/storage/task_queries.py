"""任务和账号查询的公开只读范围，不暴露连接或初始化能力。"""

from contextlib import contextmanager
from contextvars import ContextVar

from psycopg.errors import InvalidSchemaName, UndefinedColumn, UndefinedTable


class TaskSchemaUnavailable(Exception):
    """当前查询需要的表或列尚未部署。"""


MISSING_SCHEMA_ERRORS = (UndefinedTable, UndefinedColumn, InvalidSchemaName)
_readonly = ContextVar("readonly_task_query", default=False)


@contextmanager
def task_query():
    token = _readonly.set(True)
    try:
        yield
    except MISSING_SCHEMA_ERRORS as error:
        raise TaskSchemaUnavailable from error
    finally:
        _readonly.reset(token)


def readonly_task_query() -> bool:
    return _readonly.get()


__all__ = ["TaskSchemaUnavailable", "readonly_task_query", "task_query"]
