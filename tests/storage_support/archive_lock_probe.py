"""归档故障注入及会话锁独立观测。"""

from contextlib import contextmanager
from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def failed_lookup(connection, values, sources):
    require_isolated()
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1/0")


class ArchiveLockProbe:
    def __init__(self, connection):
        self._connection = connection

    def acquired(self):
        with self._connection.cursor() as cursor:
            key = postgres.qualified("retired_feature_archive_cleanup")
            cursor.execute("SELECT pg_try_advisory_lock(hashtext(%s)) AS acquired", (key,))
            acquired = cursor.fetchone()["acquired"]
            cursor.execute("SELECT pg_advisory_unlock(hashtext(%s))", (key,))
            return acquired


@contextmanager
def archive_lock_probe():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as connection:
        yield ArchiveLockProbe(connection)
