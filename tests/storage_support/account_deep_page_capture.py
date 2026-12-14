"""账号深页离线会话适配：编译实际实体语句，只向测试内替身发送文本和值。"""
from contextlib import contextmanager
from unittest.mock import patch
from sqlalchemy.engine import BindTyping
from sqlalchemy.dialects.postgresql import psycopg
from core.storage import postgres
from core.storage.accounts import listing_entities


@contextmanager
def compiled_deep_page_reads():
    class Result:
        def __init__(self, cursor):
            self._cursor = cursor

        def mappings(self):
            return self

        def one(self):
            return self._cursor.fetchone()

        def __iter__(self):
            return iter(self._cursor.fetchall())

    @contextmanager
    def session(connection):
        class Session:
            def execute(self, statement):
                # 仅归一化绑定符号的表现形式；类型、谓词和语句结构仍取真实 ORM 语句。
                dialect = psycopg.dialect(paramstyle="format")
                dialect.bind_typing = BindTyping.NONE
                compiled = statement.compile(dialect=dialect,
                    schema_translate_map={"turb": postgres.schema_name()}, render_schema_translate=True)
                values = tuple(compiled.params[key] for key in compiled.positiontup)
                with connection.cursor() as cursor:
                    cursor.execute(" ".join(str(compiled).split()), values)
                    return Result(cursor)
        yield Session()

    with patch.object(listing_entities, "orm_session", session):
        yield
