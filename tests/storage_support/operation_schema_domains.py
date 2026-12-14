"""任务与主记录分 schema 的真实隔离建数及独立数据库断言。"""
from contextlib import contextmanager
import os
import uuid
from unittest.mock import patch

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from core.storage import postgres, records
from core.storage.operations import common, legacy_task_store as legacy, schema
from tests.storage_support.isolation import drop_schema, require_isolated
from tools.test_isolated import _validate_schema


@contextmanager
def separated_domains():
    require_isolated()
    operation_schema = _validate_schema(f"test_operation_domain_{uuid.uuid4().hex[:8]}")
    with postgres.connect() as conn:
        conn.execute(f"CREATE SCHEMA {postgres.quote_identifier(operation_schema)}")
    try:
        with patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": operation_schema}), \
                patch.object(legacy, "_SCHEMA", operation_schema), \
                patch.object(legacy, "_READY_KEY", ""), \
                patch.object(schema, "_READY_KEY", ""):
            records.init()
            schema.init_operation_schema()
            yield operation_schema
    finally:
        drop_schema(operation_schema)


def _table(name, operation=False):
    require_isolated()
    _validate_schema(common._schema_name())
    return common._table(name) if operation else postgres.qualified(name)


def _create_fact(name, fields, *, operation=False, conn=None):
    """表和字段只由固定的存储测试场景传入。"""
    from contextlib import nullcontext
    values = [Jsonb(value) if isinstance(value, (dict, list)) else value for value in fields.values()]
    with nullcontext(conn) if conn is not None else postgres.connect(row_factory=dict_row) as current:
        return current.execute(
            f"INSERT INTO {_table(name, operation)} "
            f"({','.join(postgres.quote_identifier(key) for key in fields)}) "
            f"VALUES ({','.join(['%s'] * len(fields))}) RETURNING id", values,
        ).fetchone()["id"]


def _fact(name, identity, *, operation=False, conn=None):
    from contextlib import nullcontext
    with nullcontext(conn) if conn is not None else postgres.connect(row_factory=dict_row) as current:
        return current.execute(f"SELECT * FROM {_table(name, operation)} WHERE id=%s", (identity,)).fetchone()


def task_with_run(*, account_id=None, source="native_operations", source_id=None,
                  task_type="codex_retry", status="running", data=None, run_data=None, conn=None):
    token = uuid.uuid4().hex
    task_id = _create_fact("operation_tasks", {
        "task_uuid": token, "source_system": source, "source_id": source_id or token,
        "task_type": task_type, "target_type": "account", "requested_action": task_type,
        "status": status, "account_id": account_id, "data": data or {},
    }, operation=True, conn=conn)
    run_id = _create_fact("operation_runs", {
        "run_uuid": token, "task_id": task_id, "run_no": 1, "source_system": source,
        "source_id": source_id or token, "status": status, "account_id": account_id,
        "resource_family": "openai_interactive", "data": run_data or {},
    }, operation=True, conn=conn)
    from contextlib import nullcontext
    with nullcontext(conn) if conn is not None else postgres.connect() as current:
        current.execute(f"UPDATE {_table('operation_tasks', True)} SET last_run_id=%s WHERE id=%s", (run_id, task_id))
    return task_id, run_id



def account_snapshot(identity):
    return _fact("registered_accounts", identity)


def run_snapshot(identity):
    return _fact("operation_runs", identity, operation=True)


def batch_snapshot(identity):
    return _fact("operation_batches", identity, operation=True)
