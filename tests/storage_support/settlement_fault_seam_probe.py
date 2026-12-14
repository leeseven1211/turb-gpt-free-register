"""离线故障接缝的固定原事务/后继探针，覆盖 ORM 借用游标连接的路径。"""

from psycopg import OperationalError as AckLossError


def attempt_original(fault):
    with fault.connect() as connection, connection.cursor() as cursor:
        if cursor.connection is not connection:
            raise AssertionError("游标连接绕过了原事务故障代理")
        with cursor.connection.cursor() as mapped_cursor:
            mapped_cursor.execute("DELETE original")


def read_successor(fault):
    with fault.connect() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT successor")
