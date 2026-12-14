"""将同步 ORM 绑定到已有借用连接；事务和物理连接只归 PostgreSQL 层。"""
from contextlib import contextmanager
from contextvars import ContextVar

from psycopg.rows import tuple_row
from sqlalchemy import create_engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from core.storage import postgres

_BORROWED = ContextVar('orm_borrowed_connection')


class _BorrowedConnection:
    """SQLAlchemy 的 DBAPI 视图；不关闭、不提交或回滚调用方连接。"""
    def __init__(self, connection):
        self._connection = connection

    def __getattr__(self, name):
        return getattr(self._connection, name)

    def cursor(self, *args, **kwargs):
        # 只改变此游标，保留调用方 dict_row 和截止时间包装器。
        kwargs['row_factory'] = tuple_row
        return self._connection.cursor(*args, **kwargs)

    def rollback(self):
        # 方言探测、Connection.close 的清理只能结束 ORM 自己的逻辑事务。
        pass

    def commit(self):
        raise RuntimeError('ORM 不拥有调用方事务，禁止提交')

    def close(self):
        pass

    def add_notice_handler(self, handler):
        # 不向池中复用的物理连接重复注册引擎级日志回调。
        pass


class _Session(Session):
    def commit(self):
        raise RuntimeError('ORM 不拥有调用方事务，禁止提交')

    def rollback(self):
        raise RuntimeError('ORM 不拥有调用方事务，回滚须由调用方执行')


def _borrow():
    return _BorrowedConnection(_BORROWED.get())


# NullPool 既不创建也不保留物理连接；creator 只返回本次已有连接的视图。
# 唯一实际借还仍为 postgres.connect，不保存 URL 或另建 Psycopg 池。
_ENGINE = create_engine(
    'postgresql+psycopg://', creator=_borrow, poolclass=NullPool,
    pool_reset_on_return=None, use_native_hstore=False, hide_parameters=True,
)


@contextmanager
def _session(connection, *, allow_autocommit=False):
    """在当前事务内加载和 flush；结果须在退出前转换为独立值。"""
    postgres._guard_production_schema()
    if connection.autocommit and not allow_autocommit:
        raise ValueError('ORM 不支持 autocommit 连接，事务须由调用方持有')
    token = _BORROWED.set(connection)
    try:
        with _ENGINE.connect() as bound:
            bound = bound.execution_options(schema_translate_map={'turb': postgres.schema_name()})
            # 显式标记外部事务。Session.close 不对它提交或回滚。
            transaction = bound.begin()
            try:
                with _Session(
                    bind=bound, join_transaction_mode='rollback_only',
                    autobegin=False, autoflush=False, expire_on_commit=False,
                ) as session:
                    session.begin()
                    yield session
            finally:
                transaction.close()
    except DBAPIError as exc:
        # 保留原存储层错误分类、SQLSTATE 与调用方的 psycopg 异常契约。
        raise exc.orig from None
    finally:
        _BORROWED.reset(token)


@contextmanager
def orm_session(connection):
    """写入会话仅绑定已有非 autocommit 事务。"""
    with _session(connection) as session:
        yield session


class _ReadSession:
    """只暴露映射 SELECT；没有 flush、连接访问或事务控制能力。"""
    def __init__(self, session):
        self.__session = session

    def execute(self, statement):
        from sqlalchemy.sql import visitors
        from sqlalchemy.sql.elements import TextClause
        subject = getattr(statement, '_propagate_attrs', {}).get('plugin_subject')
        if (not getattr(statement, 'is_select', False) or subject is None
                or getattr(statement, '_for_update_arg', None) is not None):
            raise ValueError('只读 ORM 仅接受映射 SELECT')
        for node in visitors.iterate(statement):
            if (isinstance(node, TextClause) or getattr(node, 'is_dml', False)
                    or getattr(node, '_for_update_arg', None) is not None):
                raise ValueError('只读 ORM 禁止文本 SQL、写入语句和行锁')
        return self.__session.execute(statement)

    def scalar(self, statement):
        return self.execute(statement).scalar()

    def scalars(self, statement):
        return self.execute(statement).scalars()


@contextmanager
def orm_read_session(connection):
    """兼容原 autocommit 读取，不更改物理事务、连接选项或 SQL 次数。"""
    with _session(connection, allow_autocommit=True) as session:
        yield _ReadSession(session)
