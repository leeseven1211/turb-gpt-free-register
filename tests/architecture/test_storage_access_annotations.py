"""有限工作单元的可空注解不能掩盖原始能力或运行时私有引用。"""
import ast

import pytest

from tests.architecture.test_storage_access import write
from tools.ci.storage_access import scan
from tools.ci.storage_access.catalog_flow import finite_annotations


def model(root):
    write(root, 'class Work:\n def save(self):\n  return True\n', 'core/storage/sample.py')


@pytest.mark.parametrize('annotation,imports', [
    ('Work | None', ''),
    ('"Work | None"', ''),
    ('Maybe[Work]', 'from typing import Optional as Maybe\n'),
    ('Union[Work, None]', 'from typing import Union\n'),
    ('"Union[Work, None]"', 'from typing import Union\n'),
])
def test_optional_finite_annotation_preserves_source_kind(tmp_path, annotation, imports):
    model(tmp_path)
    write(tmp_path, imports + 'from core.storage.sample import Work\ndef run(conn: ' + annotation + '):\n service.run(conn=conn)\n')
    assert scan(tmp_path) == []


@pytest.mark.parametrize('annotation', ['Work | Any', 'Work | dict', 'list[Work]', 'Union[Work, Any]', 'None'])
def test_unknown_or_container_union_is_not_a_finite_unit(tmp_path, annotation):
    model(tmp_path)
    source = 'from typing import Any, Union\nfrom core.storage.sample import Work\ndef run(conn: ' + annotation + '):\n service.run(conn=conn)\n'
    write(tmp_path, source)
    function = ast.parse(source).body[-1]
    assert finite_annotations(tmp_path, 'core.business.example', function) == set()
    if annotation != 'list[Work]':
        assert scan(tmp_path)


@pytest.mark.parametrize('body', [
    'conn.execute(statement)',
    'return conn._connection',
    'service.run(conn=conn._connection)',
])
def test_optional_annotation_never_grants_raw_member_access(tmp_path, body):
    model(tmp_path)
    write(tmp_path, 'from core.storage.sample import Work\ndef run(conn: Work | None):\n ' + body + '\n')
    assert any(finding.rule == 'raw-db-handle' for finding in scan(tmp_path))


@pytest.mark.parametrize('use', [
    'factory = Work',
    'value = Work()',
    'def other(value=Work):\n pass',
    'def other(value=Work()):\n pass',
    'executor.submit(Work)',
    'value = Work.save',
])
def test_type_import_does_not_exempt_runtime_references(tmp_path, use):
    model(tmp_path)
    write(tmp_path, 'from core.storage.sample import Work\ndef run(conn: Work | None):\n pass\n' + use + '\n')
    assert any(finding.rule == 'storage-private-api' for finding in scan(tmp_path))


@pytest.mark.parametrize('source', [
    'class Work:\n def execute(self, sql):\n  return self.connection.execute(sql)\n',
    'import psycopg\nclass Work(psycopg.Connection):\n pass\n',
])
def test_leaky_or_driver_type_is_not_exempt_even_in_annotation(tmp_path, source):
    write(tmp_path, source, 'core/storage/sample.py')
    write(tmp_path, 'from core.storage.sample import Work\ndef run(conn: Work | None):\n service.run(conn=conn)\n')
    assert any(finding.rule == 'storage-private-api' for finding in scan(tmp_path))


def test_union_with_real_driver_never_becomes_a_finite_unit(tmp_path):
    model(tmp_path)
    write(tmp_path, 'import psycopg\nfrom core.storage.sample import Work\ndef run(conn: Work | psycopg.Connection | None):\n service.run(conn=conn)\n')
    assert any(finding.rule == 'raw-db-handle' for finding in scan(tmp_path))
