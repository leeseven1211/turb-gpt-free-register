"""SQL门禁指纹跨Python版本稳定，同时保留节点、字段和常量的全部语义。"""
import ast
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from tools.ci.storage_access.model import fingerprint


@pytest.mark.parametrize('before,after', [
    ("cur.execute('SELECT id FROM users')", "cur.execute('DELETE FROM users')"),
    ('f(value=True)', 'f(value=1)'), ('f(value=1)', 'f(value=1.0)'),
    ('f(value=None)', 'f(value="None")'), ('f(b"one")', 'f("one")'),
    ('f(1, 2)', 'f(2, 1)'), ('f(a=1)', 'f(b=1)'),
    ('x = select(User)', 'x = text(User)'),
    ('def f():\n return 1\n', '@audit\ndef f():\n return 1\n'),
])
def test_nonempty_semantic_changes_always_change_fingerprint(before, after):
    assert fingerprint(ast.parse(before)) != fingerprint(ast.parse(after))


def test_absent_generics_equal_explicit_empty_but_nonempty_is_retained():
    plain = ast.parse('def f():\n return 1\n').body[0]
    explicit = ast.parse('def f():\n return 1\n').body[0]
    explicit.type_params = []
    assert fingerprint(plain) == fingerprint(explicit)
    if 'type_params' in plain._fields:
        explicit.type_params = [ast.Name(id='T', ctx=ast.Load())]
        assert fingerprint(plain) != fingerprint(explicit)


def test_source_positions_do_not_change_semantic_fingerprint():
    assert fingerprint(ast.parse('f(1)')) == fingerprint(ast.parse('\n\n# comment\nf(1)\n'))


def test_available_python_versions_share_statement_and_owner_fingerprints(tmp_path):
    root = Path(__file__).resolve().parents[2]
    candidates = [sys.executable, shutil.which('python3')]
    pyenv = Path.home() / '.pyenv/versions'
    candidates.extend(str(pyenv / version / 'bin/python') for version in ('3.11.4', '3.12.13', '3.13.11'))
    interpreters = list(dict.fromkeys(str(Path(item).resolve()) for item in candidates if item and Path(item).is_file()))
    fixture = tmp_path / 'core/storage/fixture.py'
    fixture.parent.mkdir(parents=True)
    fixture.write_text("SQL = 'SELECT pg_advisory_xact_lock(%s)'\ndef lock(cur, value=1):\n    cur.execute(SQL, (value,))\n")
    script = '''import ast, json, sys
sys.path.insert(0, sys.argv[1])
from tools.ci.storage_access.model import fingerprint
from tools.ci.storage_access.special_sql import operations
from pathlib import Path
source = Path(sys.argv[2]).read_text()
print(json.dumps({'tree': fingerprint(ast.parse(source)),
 'ops': [r.__dict__ for r in operations('core/storage/fixture.py', source)]}, sort_keys=True))
'''
    results = []
    for interpreter in interpreters:
        process = subprocess.run([interpreter, '-I', '-B', '-c', script, str(root), str(fixture)],
                                 check=True, capture_output=True, text=True)
        results.append(json.loads(process.stdout))
    assert results and all(result == results[0] for result in results)
