"""公开目录不能赋予任意 SQL、回调连接或延迟 ORM 能力。"""
from pathlib import Path

import pytest

from tests.architecture.test_storage_access import write
from tools.ci.storage_access.api_catalog import CatalogError, generate
from tools.ci.storage_access.symbols import clear_caches


@pytest.mark.parametrize("body", [
    "return repository.read(conn=self.__connection)",
    "return repository.read(self.__connection)",
    "return repository.read(**({'conn': self.__connection} if self.__connection else {}))",
    "callback = repository.read\n  return callback(conn=self.__connection)",
    "callback = repository.read if repository else default.read\n  return callback(conn=self.__connection)",
    "handle = self.__connection\n  return repository.read(conn=handle)",
    "return getattr(repository, 'read')(conn=self.__connection)",
])
def test_work_unit_cannot_pass_private_handle_to_caller_repository(tmp_path, body):
    source = "class Work:\n def __init__(self, connection):\n  self.__handle = connection\n @property\n def __connection(self):\n  return self.__handle\n def read(self, *, repository):\n  " + body + "\ndef scope():\n with postgres.connect() as conn:\n  return Work(conn)\n"
    write(tmp_path, source, "core/storage/sample.py")
    for name in ("scope", "Work"):
        with pytest.raises(CatalogError):
            generate(tmp_path, {"core.storage.sample": [name]})


def test_work_may_use_storage_owned_repository_and_pass_values_to_callback(tmp_path):
    source = "from core.storage import owned\nclass Work:\n def __init__(self, connection):\n  self.__connection = connection\n def read(self, *, callback):\n  data = owned.read(conn=self.__connection)\n  return callback(data)\ndef scope():\n with postgres.connect() as conn:\n  return Work(conn)\n"
    write(tmp_path, source, "core/storage/sample.py")
    assert generate(tmp_path, {"core.storage.sample": ["scope", "Work"]})[1] == []


@pytest.mark.parametrize("body", [
    "conn.execute(statement, params)",
    "conn.execute(query=statement, params=params)",
    "sql = statement\n  conn.execute(sql, params)",
    "sql = 'SELECT ' + statement\n  conn.execute(sql, params)",
    "with conn.cursor() as cur:\n   cur.executemany(statement, params)",
])
def test_function_cannot_accept_caller_statement_under_any_name(tmp_path, body):
    write(tmp_path, "def lookup(statement, params):\n with postgres.connect() as conn:\n  " + body + "\n", "core/storage/sample.py")
    with pytest.raises(CatalogError, match="SQL"):
        generate(tmp_path, {"core.storage.sample": ["lookup"]})


def test_constant_statement_keeps_normal_bound_business_parameters(tmp_path):
    write(tmp_path, "def lookup(account_id, params):\n with postgres.connect() as conn:\n  conn.execute('SELECT id FROM accounts WHERE id = %s', (account_id,))\n  conn.execute('SELECT id FROM accounts WHERE id = %(id)s', params)\n  return {'id': account_id}\n", "core/storage/sample.py")
    assert generate(tmp_path, {"core.storage.sample": ["lookup"]})[1] == []


def orm_fixture(root):
    write(root, "from sqlalchemy.orm import DeclarativeBase\nclass Base(DeclarativeBase):\n pass\n", "core/storage/orm/base.py")
    write(root, "from core.storage.orm.base import Base\ndef _entity(name):\n return type(name, (Base,), {})\nOperationTask = _entity('OperationTask')\n", "core/storage/orm/entities.py")
    write(root, "from sqlalchemy.orm import Session\nclass _Session(Session):\n pass\ndef _session(connection):\n with _Session(bind=connection) as session:\n  yield session\ndef orm_session(connection):\n with _session(connection) as session:\n  yield session\n", "core/storage/orm/session.py")


@pytest.mark.parametrize("body", [
    "return OperationTask(id=task_id)",
    "return TaskAlias(id=task_id)",
    "with postgres.connect() as conn, orm_session(conn) as session:\n  return session.get(OperationTask, task_id)",
    "with postgres.connect() as conn, orm_session(conn) as session:\n  return session",
    "with postgres.connect() as conn, orm_session(conn) as session:\n  value = session.get(OperationTask, task_id)\n  return {'task': value}",
    "return _Session()",
    "return orm_session(None)",
    "with postgres.connect() as conn, orm_session(conn) as session:\n  return session if task_id else None",
    "with postgres.connect() as conn, orm_session(conn) as session:\n  return [session.get(OperationTask, value) for value in task_id]",
])
def test_actual_entity_factory_session_subclass_and_context_manager_cannot_escape(tmp_path, body):
    orm_fixture(tmp_path)
    source = "from core.storage.orm.entities import OperationTask\nfrom core.storage.orm.session import _Session, orm_session\nTaskAlias = OperationTask\ndef lookup(task_id):\n " + body + "\n"
    write(tmp_path, source, "core/storage/sample.py")
    with pytest.raises(CatalogError, match="原始句柄"):
        generate(tmp_path, {"core.storage.sample": ["lookup"]})


def test_loaded_entity_copy_and_scalar_business_value_are_allowed(tmp_path):
    orm_fixture(tmp_path)
    source = "from core.storage.orm.entities import OperationTask\nfrom core.storage.orm.session import orm_session\ndef lookup(task_id):\n with postgres.connect() as conn, orm_session(conn) as session:\n  value = session.get(OperationTask, task_id)\n  return {'id': value.id}\n"
    write(tmp_path, source, "core/storage/sample.py")
    assert generate(tmp_path, {"core.storage.sample": ["lookup"]})[1] == []


def test_real_orm_source_types_are_recognized_without_filename_heuristics():
    from tools.ci.storage_access.capabilities import orm_kind
    root = Path(__file__).resolve().parents[2]
    assert orm_kind(root, "core.storage.orm.operation_entities.OperationTask") == "model"
    assert orm_kind(root, "core.storage.orm.session._Session") == "session"


def test_caller_repository_alias_is_rejected_in_plain_function(tmp_path):
    write(tmp_path, "def lookup(repository):\n with postgres.connect() as conn:\n  call = repository.read\n  return call(conn=conn)\n", "core/storage/sample.py")
    clear_caches()
    with pytest.raises(CatalogError, match="回调"):
        generate(tmp_path, {"core.storage.sample": ["lookup"]})


def test_loaded_nested_call_results_and_deferred_callbacks_are_values(tmp_path):
    source = "def lookup(callback, register):\n with postgres.connect() as conn:\n  callback(owned.read(conn=conn))\n  register(lambda chunk, *, conn=None: owned.update(chunk, conn=conn))\n  return {}\n"
    write(tmp_path, source, "core/storage/sample.py")
    assert generate(tmp_path, {"core.storage.sample": ["lookup"]})[1] == []


@pytest.mark.parametrize("arguments, call", [
    ("*callbacks", "callbacks[0](conn=conn)"),
    ("**callbacks", "callbacks['read'](conn=conn)"),
])
def test_variadic_caller_callback_cannot_receive_raw_connection(tmp_path, arguments, call):
    write(tmp_path, f"def lookup({arguments}):\n with postgres.connect() as conn:\n  {call}\n", "core/storage/sample.py")
    with pytest.raises(CatalogError, match="回调"):
        generate(tmp_path, {"core.storage.sample": ["lookup"]})
