"""捕获域的固定合成游标；ORM编译保持同一游标与旧序列事实。"""
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from types import SimpleNamespace
import re
from unittest.mock import patch
from core.storage.orm import operation_commands, runtime_access, session
from core.storage.operations import common
from core.storage import postgres
from tests.storage_support.offline_orm_statements import statement_session

_cursor = ContextVar('captured_orm_cursor', default=None)


class _Cursor:
    def __init__(self, cursor):
        self.__cursor = cursor
        self.__returns_rows = False

    def execute(self, statement, parameters):
        text = str(statement).lower()
        self.__returns_rows = text.lstrip().startswith('select') or 'returning ' in text
        # 只统一标识符引号；物理域、语句、参数和执行次数均来自真实编译。
        statement = re.sub(r'(?<=\.)((?:operation|registration)_[a-z_]+|registered_accounts)(?=[. ,\n]|$)',
                           r'"\1"', str(statement))
        return self.__cursor.execute(statement, parameters)

    @property
    def rowcount(self):
        return self.__cursor.rowcount

    def fetchone(self):
        return self.__cursor.fetchone()

    def fetchall(self):
        if not self.__returns_rows:
            return []
        row = self.__cursor.fetchone()
        return [] if row is None else [row]


@contextmanager
def _session(connection, *, record_domain=False, **schemas):
    cursor = _Cursor(_cursor.get())
    domain = common.current_settlement_domain()
    if domain:
        schemas.setdefault('permit_schema', domain.permit_schema)
    if record_domain:
        schemas['operation_schema'] = postgres.schema_name()
    handle = SimpleNamespace(cursor=lambda **options: nullcontext(cursor))
    with statement_session(handle, **schemas) as value:
        yield value


@contextmanager
def _record_session(connection, **schemas):
    with _session(connection, record_domain=True, **schemas) as value:
        yield value


def prepare(cursor):
    connection = SimpleNamespace(cursor=lambda **options: nullcontext(cursor))
    cursor.connection = connection
    _cursor.set(cursor)


@contextmanager
def compiled_boundary():
    token = _cursor.set(None)
    try:
        with patch.object(runtime_access, 'runtime_session', _session), \
                patch.object(session, 'orm_session', _record_session), \
                patch.object(operation_commands, 'orm_session', _session):
            yield
    finally:
        _cursor.reset(token)
