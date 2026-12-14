"""账号列表的固定只读事务和 SQL 观测适配；替身安装仍由测试负责。"""
from contextlib import contextmanager
from unittest.mock import patch

from core.storage.accounts import listing, status_listing

from core.storage import admin_repository as repository, records
from tests.storage_support.isolation import require_isolated


def _version(connection, account_id):
    return connection.execute(
        f"SELECT xmin::text AS version, updated_at FROM {repository._q(records.ACCOUNTS)} WHERE id=%s",
        (account_id,),
    ).fetchone()


def account_version(account_id):
    require_isolated()
    with repository._connect() as connection:
        return _version(connection, account_id)


class _ReadOnlySnapshot:
    def __init__(self, connection):
        self._connection = connection

    def now(self):
        return self._connection.execute("SELECT CURRENT_TIMESTAMP AS now").fetchone()["now"]

    def account_version(self, account_id):
        return _version(self._connection, account_id)

    @contextmanager
    def use_for_listing(self):
        @contextmanager
        def borrowed():
            yield self._connection
        with patch.object(listing, "_connect", borrowed):
            yield


@contextmanager
def read_only_snapshot():
    require_isolated()
    with repository._connect() as connection:
        connection.execute("SET TRANSACTION READ ONLY")
        yield _ReadOnlySnapshot(connection)


class _CursorCapture:
    def __init__(self, cursor, statements):
        self._cursor = cursor
        self._statements = statements

    def __enter__(self):
        self._cursor.__enter__()
        return self

    def __exit__(self, *args):
        return self._cursor.__exit__(*args)

    def execute(self, query, params=()):
        self._statements.append(str(query))
        return self._cursor.execute(query, params)

    def __getattr__(self, name):
        return getattr(self._cursor, name)


class _ConnectionCapture:
    def __init__(self, connection, statements):
        self._connection = connection
        self._statements = statements

    def cursor(self, *args, **kwargs):
        return _CursorCapture(self._connection.cursor(*args, **kwargs), self._statements)

    def __getattr__(self, name):
        return getattr(self._connection, name)


class QueryCapture:
    def __init__(self):
        self._connect = repository._connect
        self.statements = []

    @contextmanager
    def listing_reads(self, *, polling=False):
        require_isolated()
        @contextmanager
        def captured():
            with self._connect() as connection:
                yield _ConnectionCapture(connection, self.statements)
        owner = status_listing if polling else listing
        with patch.object(owner, "_connect", captured):
            yield


class JitObserver:
    def __init__(self, on_restored):
        self._connect = repository._connect
        self._on_restored = on_restored
        self.observed = []

    @contextmanager
    def listing_reads(self):
        require_isolated()
        @contextmanager
        def observed():
            with self._connect() as connection:
                before = connection.execute("SHOW jit").fetchone()["jit"]
                yield connection
                self.observed.append(connection.execute("SHOW jit").fetchone()["jit"])
                connection.commit()
                after = connection.execute("SHOW jit").fetchone()["jit"]
                self._on_restored(before, after)
        with patch.object(listing, "_connect", observed), patch.object(status_listing, "_connect", observed):
            yield


@contextmanager
def read_only_listing():
    require_isolated()
    @contextmanager
    def connected():
        with repository._connect() as connection:
            connection.execute("SET TRANSACTION READ ONLY")
            yield connection
    with patch.object(listing, "_connect", connected):
        yield
