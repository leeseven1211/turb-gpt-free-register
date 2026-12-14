"""账号用例共用样本与替身；不执行真实远端操作。"""
from copy import deepcopy
from contextlib import contextmanager
from unittest.mock import patch

class _SqlCaptureCursor:
    """记录列表的只读 SQL，并模拟共用查询返回的总数行。"""

    def __init__(self, statements):
        self.statements = statements

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=()):
        text = str(sql)
        if not text.lstrip().upper().startswith(("SELECT", "WITH", "SET LOCAL JIT = OFF")):
            raise AssertionError("account list capture emitted a non-SELECT")
        self.statements.append((text, deepcopy(list(params))))

    def fetchone(self):
        return {"total": 0, "latest": None, "version": 0}

    def fetchall(self):
        if "FULL JOIN summary ON FALSE" in self.statements[-1][0]:
            return [{"id": None, "facet": None, "value": None, "count": 0, "latest": None}]
        if "__matched_total" in self.statements[-1][0]:
            return [{"id": None, "__matched_total": 0, "__matched_latest": None}]
        return []

class _SqlCaptureConnection:
    def __init__(self, statements):
        self.statements = statements

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self, *_args, **_kwargs):
        return _SqlCaptureCursor(self.statements)


@contextmanager
def compiled_account_reads():
    """离线路由替身编译真实 ORM 聚合，SQL 与原生查询一同独立断言。"""
    from sqlalchemy.dialects.postgresql import psycopg
    from core.storage.accounts import listing_entities
    class Result:
        def __init__(self, row):
            self.__row = row
        def mappings(self):
            return self
        def one(self):
            return self.__row
    @contextmanager
    def session(connection):
        class Session:
            def execute(self, statement):
                compiled = statement.compile(dialect=psycopg.dialect())
                with connection.cursor() as cursor:
                    cursor.execute(str(compiled), compiled.params)
                    return Result(cursor.fetchone())
        yield Session()
    with patch.object(listing_entities, "orm_session", session):
        yield
