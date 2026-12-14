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
def orm_session(connection):
    """在当前事务内加载和 flush；结果须在退出前转换为独立值。"""
    postgres._guard_production_schema()
    if connection.autocommit:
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
