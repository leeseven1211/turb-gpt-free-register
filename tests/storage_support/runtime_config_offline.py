"""配置快照的离线游标替身与 SQL 次数观测；不创建真实连接。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.storage import runtime_config as store


def connection(cipher, *, exists=True, metadata=None, values=None, corrupt=()):

    encrypted = {key: ('corrupt' if key in corrupt else cipher.encrypt(value.encode()).decode())
                 for key, value in (values or {}).items()}

    class Cursor:
        rows = []

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def execute(self, query, params=None):
            statements.append((query, params))
            if query.startswith('SELECT to_regclass'):
                self.rows = [{'relation': 'runtime_config_meta' if exists else None}]
            elif query.startswith('SELECT active, revision') or (query.startswith('SELECT') and 'runtime_config_meta.active' in query and 'LEFT OUTER JOIN' not in query):
                self.rows = [metadata] if metadata else []
            elif query.startswith('SELECT m.active, m.revision, v.key, v.value_encrypted') or 'LEFT OUTER JOIN' in query:
                if not metadata:
                    # The real LEFT JOIN has no rows when the singleton
                    # metadata row is absent.
                    self.rows = []
                    return
                active = bool(metadata['active'])
                revision = metadata['revision']
                selected = None if params is None else params[0]
                if not active or selected == []:
                    joined = [None]
                else:
                    keys = encrypted if selected is None else {
                        key: encrypted[key] for key in set(selected) & set(encrypted)
                    }
                    joined = sorted(keys) or [None]
                self.rows = [
                    {
                        'active': active,
                        'revision': revision,
                        'key': key,
                        'value_encrypted': encrypted[key] if key is not None else None,
                    }
                    for key in joined
                ]
            else:
                raise AssertionError('unexpected SQL in read-only snapshot')

        def fetchone(self):
            return self.rows[0] if self.rows else None

        def fetchall(self):
            return self.rows

    class Connection:
        def cursor(self, **_):
            return Cursor()

    statements = []
    return OfflineConfig(Connection()), StatementObservations(statements)


class StatementObservations:
    def __init__(self, statements):
        self.__statements = statements

    def __len__(self):
        return len(self.__statements)

    @property
    def last_keys(self):
        return self.__statements[-1][1][0]

    @property
    def snapshot_reads(self):
        return sum(query.startswith('SELECT m.active, m.revision') or 'LEFT OUTER JOIN' in query for query, _ in self.__statements)


class OfflineConfig:
    def __init__(self, connection):
        self.__connection = connection

    def read_snapshot(self, *, keys=None):
        return store.read_snapshot(conn=self.__connection, keys=keys)

    def read_values(self):
        return store.read_values(conn=self.__connection)

    def current_revision(self):
        return store.current_revision(conn=self.__connection)

    def policy(self):
        from core.operations import concurrency
        return concurrency._policy(self.__connection)

    @contextmanager
    def bound(self):
        token = store._CURRENT_CONNECTION.set(self.__connection)
        try:
            yield
        finally:
            store._CURRENT_CONNECTION.reset(token)


@contextmanager
def unqualified_tables():
    from tests.storage_support.orm_runtime import config_statement_session
    with patch.object(store.postgres_store, 'qualified', side_effect=lambda name: name), patch.object(
        store.config_entities, 'orm_read_session', offline_statement_session
    ):
        yield


@contextmanager
def offline_statement_session(connection):
    from tests.storage_support.orm_runtime import config_statement_session

    class Mappings(list):
        def first(self):
            return self[0] if self else None

    with config_statement_session(connection) as original:
        class Session:
            def execute(self, statement):
                rows = original.execute(statement).mappings()
                class Result:
                    def mappings(self):
                        return Mappings(rows)
                return Result()
        yield Session()
