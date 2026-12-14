"""专用SQL按操作登记与ORM正向证明；全程AST，不连接数据库。"""
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys

import pytest

from tools.ci.storage_access.special_sql import operations, scan_special_sql
from tests.architecture.test_storage_access_ci import commit, repository, run

PATH = 'core/storage/example.py'


def source(root, text):
    path = root / PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def approve(text):
    return [{**asdict(row), 'category': 'postgres-capability', 'reason': 'PostgreSQL事务advisory锁，保留锁粒度',
             'tables': 'pg_catalog.pg_locks', 'transaction': '调用者原事务',
             'regression': 'tests/architecture/test_storage_special_sql.py'}
            for row in operations(PATH, text)]


@pytest.mark.parametrize('statement', [
    "conn.execute('SELECT id FROM users')", "cur.execute('UPDATE users SET active=true')",
    "cur.executemany('DELETE FROM users WHERE id=%s', values)",
    "session.execute('SELECT id FROM users')", "conn.exec_driver_sql('SELECT id FROM users')",
    "session.scalar('SELECT id FROM users')", "session.scalars('SELECT id FROM users')",
    "execute = conn.execute\n    execute('SELECT id FROM users')",
    "execute = conn.execute\n    alias = execute\n    alias('SELECT id FROM users')",
])
def test_new_raw_execution_fails_regardless_of_receiver_name(tmp_path, statement):
    source(tmp_path, 'def read(conn, cur, session, values):\n    ' + statement + '\n')
    findings = scan_special_sql(tmp_path, registry=[])
    assert findings and all(item.rule == 'unregistered-special-sql' for item in findings)


@pytest.mark.parametrize('imports, expression', [
    ('from sqlalchemy import text', "text('SELECT id FROM users')"),
    ('from sqlalchemy import text as sql', "sql('UPDATE users SET active=true')"),
    ('import sqlalchemy as sa', "sa.text('SELECT id FROM users')"),
    ('from sqlalchemy import text', "alias('SELECT id FROM users')"),
    ('from sqlalchemy import literal_column', "literal_column('SELECT id FROM users')"),
])
def test_text_wrapping_still_requires_registration(tmp_path, imports, expression):
    alias = '    alias = text\n' if expression.startswith('alias') else ''
    source(tmp_path, imports + '\ndef read(session):\n' + alias + f'    session.execute({expression})\n')
    findings = scan_special_sql(tmp_path, registry=[])
    assert any(item.rule == 'unregistered-special-sql' for item in findings)
    assert any(row.kind == 'orm-text' for row in operations(PATH, (tmp_path / PATH).read_text()))


def test_mapped_expressions_and_reassigned_chains_remain_legal(tmp_path):
    text = '''from sqlalchemy import select, update, insert, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert

def read(session, model):
    query = select(model).where(model.id == 1)
    query = query.order_by(model.id)
    session.execute(query)
    session.scalar(select(model.id))
    session.execute(update(model).where(model.id == 1).values(active=True))
    session.execute(pg_insert(model).values(id=1).on_conflict_do_nothing())
    session.execute(delete(model).where(model.id == 1))
'''
    source(tmp_path, text)
    assert scan_special_sql(tmp_path, registry=[]) == []


def test_registered_lock_is_exact_and_new_same_function_crud_fails(tmp_path):
    text = "def lock(conn):\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n"
    file = source(tmp_path, text)
    registry = approve(text)
    assert scan_special_sql(tmp_path, registry=registry) == []
    file.write_text(text + "    conn.execute('SELECT id FROM users')\n")
    assert any(row.rule == 'unregistered-special-sql' for row in scan_special_sql(tmp_path, registry=registry))


@pytest.mark.parametrize('changed', [
    "def lock(conn):\n    conn.execute('SELECT id FROM users')\n",
    "def another(conn):\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n",
    "def lock(conn):\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n",
])
def test_changed_moved_or_duplicated_operation_cannot_reuse_registration(tmp_path, changed):
    old = "def lock(conn):\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n"
    source(tmp_path, changed)
    assert scan_special_sql(tmp_path, registry=approve(old))


def test_changing_external_query_constant_invalidates_owner_fingerprint(tmp_path):
    old = "SQL = 'SELECT pg_advisory_xact_lock(%s)'\ndef lock(conn):\n    conn.execute(SQL, (1,))\n"
    source(tmp_path, old.replace('SELECT pg_advisory_xact_lock(%s)', 'SELECT id FROM users'))
    assert scan_special_sql(tmp_path, registry=approve(old))


def test_only_reviewed_text_fragment_is_allowed(tmp_path):
    old = 'from sqlalchemy import select, literal_column\ndef read(session, model):\n    session.execute(select(model.id, literal_column("xmin")))\n'
    source(tmp_path, old)
    assert scan_special_sql(tmp_path, registry=approve(old)) == []
    source(tmp_path, old.replace('"xmin"', '"SELECT id FROM users"'))
    assert scan_special_sql(tmp_path, registry=approve(old))


def test_missing_reason_and_duplicate_entries_fail_closed(tmp_path):
    text = "def lock(conn):\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n"
    source(tmp_path, text)
    entries = approve(text)
    with pytest.raises(ValueError):
        scan_special_sql(tmp_path, registry=entries * 2)
    entries[0]['reason'] = ''
    with pytest.raises(ValueError):
        scan_special_sql(tmp_path, registry=entries)


def test_renamed_builder_is_not_proof_for_plain_sql(tmp_path):
    text = '''from sqlalchemy import select

def read(session):
    select = lambda value: value
    session.execute(select('SELECT id FROM users'))
'''
    source(tmp_path, text)
    assert scan_special_sql(tmp_path, registry=[])


def test_strict_and_trusted_entry_both_reject_new_internal_raw_sql(tmp_path):
    root, _ = repository(tmp_path)
    base = commit(root)
    source(root, "def read(conn):\n    conn.execute('SELECT id FROM users')\n")
    entry = root / 'tools/ci/check_storage_access.py'
    result = subprocess.run([sys.executable, '-B', str(entry), '--root', str(root), '--strict'],
                            capture_output=True, text=True)
    assert result.returncode == 1 and 'unregistered-special-sql' in result.stdout
    assert run(root, base).returncode == 1
    # 待检工作树新增登记不能修改可信版本的审阅结果。
    registry = root / 'tools/ci/storage_access/special_sql_operations.json'
    registry.write_text(json.dumps({'version': 1, 'operations': approve((root / PATH).read_text())}))
    assert run(root, base).returncode == 2


def test_deleting_registered_file_requires_registration_cleanup(tmp_path):
    text = "def lock(conn):\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n"
    folder = tmp_path / 'tools/ci/storage_access'
    folder.mkdir(parents=True)
    (folder / 'special_sql_operations.json').write_text('{}')
    assert any(item.rule == 'stale-special-sql-registration'
               for item in scan_special_sql(tmp_path, registry=approve(text)))


def test_changing_query_builder_invalidates_call_registration(tmp_path):
    old = "def query():\n    return 'SELECT pg_advisory_xact_lock(%s)'\ndef lock(conn):\n    conn.execute(query(), (1,))\n"
    source(tmp_path, old.replace('SELECT pg_advisory_xact_lock(%s)', 'SELECT id FROM users'))
    assert scan_special_sql(tmp_path, registry=approve(old))


@pytest.mark.parametrize('imports, call', [
    ('from core.storage.orm.domain_commands import execute as run', "run(conn, 'SELECT id FROM users')"),
    ('from core.storage.orm.domain_commands import one', "one(conn, 'SELECT id FROM users')"),
    ('from core.storage.orm import bulk_commands as commands', "commands.execute(conn, 'SELECT id FROM users')"),
    ('', "getattr(conn, 'execute')('SELECT id FROM users')"),
])
def test_imported_or_dynamic_execution_proxy_requires_proof(tmp_path, imports, call):
    source(tmp_path, imports + '\ndef read(conn):\n    ' + call + '\n')
    assert scan_special_sql(tmp_path, registry=[])


def test_imported_finite_orm_adapter_accepts_entity_expression(tmp_path):
    source(tmp_path, 'from sqlalchemy import select\nfrom core.storage.orm.domain_commands import one\ndef read(conn, model):\n    one(conn, select(model.id).where(model.id == 1))\n')
    assert scan_special_sql(tmp_path, registry=[]) == []


def test_typed_entity_change_is_not_a_generic_statement_sink(tmp_path):
    source(tmp_path, "from core.storage.orm.operation_commands import change\ndef write(conn, model):\n    change(conn, model, {'active': True}, model.id == 1)\n")
    assert scan_special_sql(tmp_path, registry=[]) == []


def test_keyword_entity_expression_is_legal_but_keyword_text_is_not(tmp_path):
    old = "from sqlalchemy import select\ndef read(session, model):\n    session.execute(statement=select(model.id))\n"
    source(tmp_path, old)
    assert scan_special_sql(tmp_path, registry=[]) == []
    source(tmp_path, old.replace('select(model.id)', "'SELECT id FROM users'"))
    assert scan_special_sql(tmp_path, registry=[])
