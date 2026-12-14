"""合成游标编译实际 ORM 语句；不建立或借用数据库连接。"""
from contextlib import contextmanager, nullcontext
import json
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import psycopg
from sqlalchemy.sql.elements import quoted_name
from core.storage.orm import operation_commands, runtime_access, session, bulk_commands
from core.storage.operations import common
from core.storage import postgres


def bind_cursor(cursor):
    connection = SimpleNamespace(cursor=lambda **options: nullcontext(cursor))
    cursor.connection = connection
    return connection


@contextmanager
def statement_session(connection, **schemas):
    class Result:
        def __init__(self, cursor):
            self.cursor = cursor
            self.rowcount = getattr(cursor, 'rowcount', 0)

        def mappings(self):
            return self

        def first(self):
            return self.cursor.fetchone()

        def __iter__(self):
            return iter(self.cursor.fetchall())

    class Bind:
        def execution_options(self, *, schema_translate_map):
            schemas['operation_schema'] = schema_translate_map['turb']
            return self

    class Session:
        bind = Bind()

        def scalar(self, statement):
            row = self.execute(statement).first()
            if row is None:
                return None
            model = statement.column_descriptions[0]['entity']
            return model(**{column.key: row[column.key] for column in model.__table__.columns if column.key in row})

        def execute(self, statement, **options):
            domain = common.current_settlement_domain()
            operation_schema = schemas.get('operation_schema') or (domain.operation_schema if domain else 'test_origin')
            permit_schema = schemas.get('permit_schema') or (domain.permit_schema if domain else postgres.schema_name())
            compiled = statement.compile(dialect=psycopg.dialect(paramstyle='format'), schema_translate_map={
                'turb': quoted_name(operation_schema, True), 'permit': quoted_name(permit_schema, True),
                'record': quoted_name(permit_schema, True),
            }, render_schema_translate=True)
            parameters = []
            for key in compiled.positiontup:
                value = compiled.params[key]
                bind = compiled.binds[key]
                parameters.append(json.dumps(value, ensure_ascii=False) if isinstance(bind.type, JSON) else value)
            with connection.cursor() as cursor:
                cursor.execute(str(compiled), tuple(parameters))
                return Result(cursor)

    yield Session()


@contextmanager
def compiled_boundary():
    with patch.object(runtime_access, 'runtime_session', statement_session), \
            patch.object(session, 'orm_session', statement_session), \
            patch.object(operation_commands, 'orm_session', statement_session), \
            patch.object(bulk_commands, 'runtime_session', statement_session):
        yield
