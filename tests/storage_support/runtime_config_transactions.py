"""配置仓储显式事务契约的有限测试动作；连接仅由本模块持有。"""
from contextlib import contextmanager

from core.storage import postgres, runtime_config as store
from tests.storage_support.isolation import require_isolated


class ConfigTransaction:
    def __init__(self, connection):
        self.__connection = connection

    def write_values(self, values, **options):
        require_isolated()
        if options.keys() - {'activate', 'source'}:
            raise TypeError('配置事务不接受额外参数')
        return store.write_values(values, conn=self.__connection, **options)

    def read_values(self, *, keys=None):
        require_isolated()
        return store.read_values(conn=self.__connection, keys=keys)

    def read_snapshot(self, *, keys=None):
        require_isolated()
        return store.read_snapshot(conn=self.__connection, keys=keys)

    def current_revision(self):
        require_isolated()
        return store.current_revision(conn=self.__connection)

    def is_active(self):
        require_isolated()
        return store.is_active(conn=self.__connection)

    def schema_presence(self, schema):
        require_isolated()
        from tools.test_isolated import _validate_schema
        _validate_schema(schema)
        with self.__connection.cursor() as cur:
            cur.execute("SELECT to_regnamespace(%s)", (schema,))
            return cur.fetchone()[0]

    def ensure_tables(self):
        require_isolated()
        return store.ensure_tables(self.__connection)

    @contextmanager
    def nested(self):
        require_isolated()
        with store.transaction() as connection:
            yield self if connection is self.__connection else ConfigTransaction(connection)


@contextmanager
def transaction():
    require_isolated()
    with store.transaction() as connection:
        yield ConfigTransaction(connection)


@contextmanager
def external_transaction(*, autocommit=False):
    require_isolated()
    with postgres.connect(autocommit=autocommit) as connection:
        yield ConfigTransaction(connection)
