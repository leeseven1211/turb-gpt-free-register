"""注册 ORM 验证的合成事实与独立数据库断言。"""
from contextlib import contextmanager
from core.storage import postgres, registration
from tests.storage_support.orm_rows import mapped_operations, query_count


def initialize():
    registration.reset_ready()
    registration.init()


def set_private(attempt_id):
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"UPDATE {postgres.qualified('registration_attempts')} "
                       "SET private_context=%s::jsonb WHERE id=%s",
                       ('{"password":"synthetic-private"}', attempt_id))


def assert_attempt_exists(test, attempt_id, *, present=True):
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"SELECT id FROM {postgres.qualified('registration_attempts')} WHERE id=%s", (attempt_id,))
        test.assertEqual(cursor.fetchone() is not None, present)
