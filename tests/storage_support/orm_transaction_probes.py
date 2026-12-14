"""ORM 事务的有限探针，不向测试返回连接或 Session。"""

from contextlib import contextmanager
import time

from sqlalchemy import select, text

from core.storage import postgres as pg
from core.storage.orm.session import orm_session
from tests.storage_support.isolation import require_isolated


class TransactionProbe:
    def __init__(self, connection):
        self._connection = connection

    def divide_by_zero(self):
        with self._connection.transaction():
            with orm_session(self._connection) as session:
                session.scalar(text("SELECT 1/0"))

    def value_after_error(self):
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT 3")
            return cursor.fetchone()[0]

    def reject_commit(self):
        self._session.commit()

    @contextmanager
    def borrowed_commit_scope(self):
        with orm_session(self._connection) as session:
            self._session = session
            session.execute(text("INSERT INTO orm_commit_fixture VALUES (2)"))
            try:
                yield
            finally:
                del self._session

    def commit_fixture_count(self):
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM orm_commit_fixture")
            return cursor.fetchone()[0]


@contextmanager
def transaction_probe(*, commit_fixture=False):
    require_isolated()
    with pg.connect() as connection:
        if commit_fixture:
            with connection.cursor() as cursor:
                cursor.execute("CREATE TEMP TABLE orm_commit_fixture(value integer) ON COMMIT DROP")
        yield TransactionProbe(connection)


def sleep_past_deadline():
    require_isolated()
    with pg.connect(deadline=time.monotonic() + 0.15) as connection:
        with orm_session(connection) as session:
            session.scalar(text("SELECT pg_sleep(1)"))


def query_after_deadline():
    require_isolated()
    with pg.connect(deadline=time.monotonic() + 0.3) as connection:
        with orm_session(connection) as session:
            session.scalar(select(1))
            time.sleep(0.35)
            session.scalar(select(2))


def read_only_value():
    require_isolated()
    with pg.connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION READ ONLY")
        with orm_session(connection) as session:
            return session.scalar(select(1))


@contextmanager
def advisory_lock_owner():
    require_isolated()
    with pg.connect() as owner:
        with orm_session(owner) as session:
            session.execute(text("SELECT pg_advisory_xact_lock(81235)"))
        yield


def contend_advisory_lock():
    require_isolated()
    with pg.connect() as contender:
        with contender.cursor() as cursor:
            cursor.execute("SET LOCAL lock_timeout='80ms'")
            cursor.execute("SELECT pg_advisory_xact_lock(81235)")


def query_with_autocommit():
    require_isolated()
    with pg.connect() as connection:
        connection.autocommit = True
        try:
            with orm_session(connection) as session:
                session.scalar(select(1))
        finally:
            connection.autocommit = False
