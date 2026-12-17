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


def execute_cleanup(job, *, domain):
    """固定清理命令，原模块动态替换点和原连接保持不变。"""
    from core.storage.operations import settlements
    return settlements._execute_cleanup(job, domain=domain)


def cleanup_obligations(intent):
    from core.storage.operations import settlements
    return settlements._obligations(intent)


def write_disposition(cursor, *, ticket, result):
    from core.storage.operations import settlements
    return settlements.write_disposition(cursor, ticket=ticket, result=result)


def reset_cleanup_scan(domain_id):
    from core.storage.operations import settlements
    settlements._CLEANUP_SCAN_CURSORS.pop(domain_id, None)


def claim_cleanup(*, domain):
    from core.storage.operations import settlements
    return settlements._claim_cleanup(domain=domain)


def initialized_account_lock(cursor, account_id, *, for_update):
    return common._settlement_account(cursor, account_id, for_update=for_update)


def read_receipt(cursor, intent, origin):
    from core.storage.operations import settlements
    return settlements._read_cur(cursor, intent, origin)


def complete_log_cleanup(job, *, domain, disposition, error_code, detail):
    from core.storage.operations import settlement_cleanup_queue
    return settlement_cleanup_queue._complete_cleanup(job, domain=domain, disposition=disposition,
                                                      error_code=error_code, detail=detail)


def execute_log_cleanup(job, *, domain):
    from core.storage.operations import settlement_resource_cleanup
    return settlement_resource_cleanup._execute_cleanup(job, domain=domain)


def queries_lock_original_run(statements):
    for query, _ in statements:
        text = str(query).replace('"', '').lower()
        if 'task_type' in text and 'for update of' in text and 'operation_runs' in text:
            return True
    return False


def saved_cleanup_detail(parameters):
    if isinstance(parameters, dict):
        value = parameters['disposition']
        return json.loads(value) if isinstance(value, str) else value
    return json.loads(parameters[4])


def cleanup_insert_observations(statements):
    fields = ('receipt_id', 'domain_id', 'run_id', 'run_uuid', 'execution_id', 'permit_id',
              'action_kind', 'resource_identity', 'payload', 'blocks_permit', 'disposition')
    result = []
    for query, parameters in statements:
        if 'INSERT INTO' not in str(query) or 'operation_settlement_cleanup' not in str(query):
            continue
        if isinstance(parameters, dict):
            suffixes = [''] if 'action_kind' in parameters else [
                f'_m{index}' for index in range(len(parameters)) if f'action_kind_m{index}' in parameters]
            for suffix in suffixes:
                if parameters['action_kind' + suffix] == 'run_log':
                    result.append(tuple(json.dumps(parameters[field + suffix], ensure_ascii=False)
                        if field in {'payload', 'disposition'} else parameters[field + suffix] for field in fields))
        elif parameters[6] == 'run_log':
            result.append(parameters)
    return result
