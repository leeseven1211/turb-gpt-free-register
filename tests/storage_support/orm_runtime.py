"""运行时 ORM 测试的隔离库建表和底层事务观测。"""
from contextlib import contextmanager

from sqlalchemy.dialects.postgresql import psycopg

from core.storage import postgres, runtime_workers
from core.storage.orm.runtime_entities import RuntimeWorker
from core.storage.orm.session import orm_session


def warm_runtime():
    postgres.ensure_schema()
    with postgres.connect() as conn:
        runtime_workers.ensure_tables(conn)
        # 排除唯一引擎首次使用时的方言探测。
        with orm_session(conn):
            pass


def rollback_worker_generation(test):
    identity = {'host': 'test-host', 'pid': 123, 'process_start': 'synthetic-start',
                'mode': 'worker', 'release': 'synthetic-sha'}
    try:
        with postgres.connect() as conn:
            runtime_workers.begin_generation('rollback-worker', 'nonce-a', identity, conn=conn)
            with orm_session(conn) as session:
                test.assertIsNotNone(session.get(RuntimeWorker, 'rollback-worker'))
            raise RuntimeError('synthetic rollback')
    except RuntimeError:
        pass
    test.assertFalse(runtime_workers.read_worker('rollback-worker')['present'])


@contextmanager
def statement_session(connection):
    """纯单元用例编译真实映射语句，原合成游标继续控制返回和故障。"""
    class Result:
        def __init__(self, rows):
            self.rows = rows
            self.row = rows[0] if rows else None

        def mappings(self):
            return self

        def first(self):
            return self.row

        def __iter__(self):
            return iter(self.rows)

    class Session:
        def execute(self, statement):
            compiled = statement.compile(dialect=psycopg.dialect(paramstyle='format'))
            parameters = tuple(compiled.params[key] for key in compiled.positiontup) or None
            with connection.cursor() as cursor:
                cursor.execute(str(compiled), parameters)
                if hasattr(cursor, 'fetchall'):
                    return Result(cursor.fetchall())
                row = cursor.fetchone()
                return Result([] if row is None else [row])

        def scalar(self, statement):
            row = self.execute(statement).row
            return next(iter(row.values())) if row is not None else None

    yield Session()


def sql_mentions_relation(statement, qualified):
    """只规范化标识符引号，保留表匹配与原有故障/计数触发条件。"""
    return qualified.replace('"', '') in statement.replace('"', '')


@contextmanager
def config_statement_session(connection):
    """旧快照替身只关注 keys；过滤映射实体增加的 id=1 绑定常量。"""
    class Session:
        def execute(self, statement):
            compiled = statement.compile(dialect=psycopg.dialect(paramstyle='format'))
            parameters = (compiled.params['keys'],) if 'keys' in compiled.params else None
            with connection.cursor() as cursor:
                cursor.execute(str(compiled), parameters)
                rows = cursor.fetchall()
            class Result:
                def mappings(self):
                    return rows
            return Result()
    yield Session()


def assert_worker_autocommit_cas(test):
    from tests.storage_support.orm_rows import query_count
    identity = {'host': 'test-host', 'pid': 123, 'process_start': 'synthetic-start',
                'mode': 'worker', 'release': 'synthetic-sha'}
    with postgres.connect(autocommit=True) as connection, query_count() as queries:
        token = runtime_workers.begin_generation('auto-worker', 'nonce-a', identity, conn=connection)
        test.assertTrue(runtime_workers.heartbeat(token, {'state': 'running', 'ready': True}, conn=connection))
        newer = runtime_workers.begin_generation('auto-worker', 'nonce-b', identity, conn=connection)
        test.assertEqual(newer.generation, token.generation + 1)
        test.assertFalse(runtime_workers.heartbeat(token, {'state': 'running'}, conn=connection))
        test.assertEqual(queries.count, 4)
        test.assertEqual(connection.info.transaction_status.name, 'IDLE')
        test.assertFalse(runtime_workers.read_worker('auto-worker', conn=connection)['ready'])
