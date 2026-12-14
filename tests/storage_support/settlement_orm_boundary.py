"""离线结算边界编译真实 ORM 语句，保留游标回执、错误注入和独立断言。"""
from contextlib import contextmanager
import json
import re
from unittest.mock import patch
from sqlalchemy.dialects.postgresql import psycopg
from sqlalchemy.sql.elements import quoted_name
from core.storage.orm import operation_commands, runtime_access, session as orm_sessions
from core.storage.operations import common


def bind_cursor(cursor):
    cursor.connection.cursor.return_value.__enter__.return_value = cursor


def bind_connection(connection):
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.connection = connection


@contextmanager
def _session(connection, **schemas):
    class Result:
        def __init__(self, cursor):
            self.__cursor = cursor
            self.rowcount = getattr(cursor, "rowcount", 0)

        def mappings(self):
            return self

        def first(self):
            return self.__cursor.fetchone()

        def __iter__(self):
            return iter(self.__cursor.fetchall())

    class Bind:
        def execution_options(self, *, schema_translate_map):
            schemas["operation_schema"] = schema_translate_map["turb"]
            return self

    class Session:
        bind = Bind()

        def scalar(self, statement):
            row = self.execute(statement).first()
            if row is None:
                return None
            model = statement.column_descriptions[0]["entity"]
            fields = {column.key for column in model.__table__.columns}
            return model(**{key: value for key, value in row.items() if key in fields})

        def execute(self, statement, **options):
            domain = common.current_settlement_domain()
            operation_schema = schemas.get("operation_schema") or (domain.operation_schema if domain else "test_origin")
            permit_schema = schemas.get("permit_schema") or (domain.permit_schema if domain else operation_schema)
            compiled = statement.compile(dialect=psycopg.dialect(), schema_translate_map={
                "turb": quoted_name(operation_schema, True), "permit": quoted_name(permit_schema, True),
                "record": quoted_name(permit_schema, True),
            }, render_schema_translate=True)
            with connection.cursor() as cursor:
                cursor.execute(str(compiled), compiled.params)
                return Result(cursor)

    yield Session()


@contextmanager
def compiled_boundary():
    with patch.object(runtime_access, "runtime_session", _session), \
            patch.object(orm_sessions, "orm_session", _session), \
            patch.object(operation_commands, "orm_session", _session):
        yield


def persisted_receipt_result(cursor):
    for call in cursor.execute.call_args_list:
        if "INSERT INTO" not in str(call.args[0]) or "operation_settlement_receipts" not in str(call.args[0]):
            continue
        value = call.args[1]["actual_result"]
        return json.loads(value) if isinstance(value, str) else value
    raise AssertionError("没有观察到真实映射生成的回执 INSERT")


def unfinished_resource_features(cursor):
    features = set()
    for call in cursor.execute.call_args_list:
        query, params = str(call.args[0]), call.args[1]
        if "operation_resources" not in query or not isinstance(params, dict):
            continue
        match = re.search(r"\.state\s*(?:!=|<>)\s*%\(([^)]+)\)s", query)
        if match and params.get(match[1]) == "released":
            features.add("released_resources_excluded")
    return features


def cleanup_scan_cursor(call):
    parameters = call.args[1]
    if isinstance(parameters, dict):
        return next(value for key, value in parameters.items() if key.startswith("id_"))
    return parameters[1]


def unfinished_cleanup_features(query, params):
    features = set()
    for match in re.finditer(r"\.state\s*(?:!=|<>)\s*%\(([^)]+)\)s", query):
        features.add("excludes_" + str(params[match[1]]))
    return features
