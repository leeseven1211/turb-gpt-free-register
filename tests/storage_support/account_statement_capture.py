"""账号查询语句观测的固定驱动替换点。"""
from psycopg import Cursor


def cursor_target():
    return Cursor


def original_execute():
    return Cursor.execute


def postgres_target():
    from core.storage import postgres

    return postgres


def original_connect():
    return postgres_target().connect


def task_query_scope():
    from core.storage.task_query_context import task_query

    return task_query()
