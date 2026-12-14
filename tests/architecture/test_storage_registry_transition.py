"""专用登记必须经可信前置提交授权，摘要匹配后仍完整扫描源码。"""
from dataclasses import asdict
import hashlib
import json

import pytest

from tests.architecture.test_storage_access_ci import commit, repository, run
from tools.ci.storage_access.special_sql import operations

REGISTRY = 'tools/ci/storage_access/special_sql_operations.json'
APPROVAL = 'tools/ci/storage_access/next_registry.sha256'
SOURCE = 'core/storage/example.py'
TEXT = "def lock(conn):\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n"


def candidate_registry(*, bad_fingerprint=False):
    entry = {**asdict(operations(SOURCE, TEXT)[0]), 'category': 'postgres-capability',
             'reason': '事务锁', 'tables': 'pg_catalog.pg_locks', 'transaction': '调用者原事务',
             'regression': 'tests/architecture/test_storage_registry_transition.py'}
    if bad_fingerprint:
        entry['statement'] = '0' * 64
    return json.dumps({'version': 1, 'operations': [entry]}).encode()


def approval(old, new):
    return f'{hashlib.sha256(old).hexdigest()} {hashlib.sha256(new).hexdigest()}\n'


def prepare(tmp_path, *, bad_fingerprint=False):
    root, _ = repository(tmp_path)
    baseline = commit(root)
    old = (root / REGISTRY).read_bytes()
    new = candidate_registry(bad_fingerprint=bad_fingerprint)
    (root / APPROVAL).write_text(approval(old, new))
    return root, baseline, old, new


def apply_candidate(root, new):
    path = root / SOURCE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEXT)
    (root / REGISTRY).write_bytes(new)


def test_first_commit_only_authorizes_then_second_commit_scans_new_registry(tmp_path):
    root, baseline, _, new = prepare(tmp_path)
    # 第一提交只包含预审摘要；可信旧登记和工作树登记仍相同。
    assert run(root, baseline).returncode == 0
    reviewed = commit(root)
    assert run(root, reviewed).returncode == 0
    apply_candidate(root, new)
    (root / APPROVAL).unlink()
    assert run(root, reviewed).returncode == 0
    applied = commit(root)
    assert run(root, applied).returncode == 0


def test_worktree_cannot_approve_its_own_registry(tmp_path):
    root, baseline, _, new = prepare(tmp_path)
    apply_candidate(root, new)
    assert run(root, baseline).returncode == 2


@pytest.mark.parametrize('change', ['old', 'new', 'format'])
def test_trusted_approval_requires_both_exact_byte_digests(tmp_path, change):
    root, _, old, new = prepare(tmp_path)
    if change == 'old':
        (root / APPROVAL).write_text(approval(old + b' ', new))
    elif change == 'format':
        (root / APPROVAL).write_text(approval(old, new) + '额外授权')
    reviewed = commit(root)
    apply_candidate(root, new + (b' ' if change == 'new' else b''))
    # 即使工作树补写正确摘要，可信提交中的错误摘要仍必须失败。
    (root / APPROVAL).write_text(approval(old, (root / REGISTRY).read_bytes()))
    assert run(root, reviewed).returncode == 2


@pytest.mark.parametrize('change', ['source', 'fingerprint', 'boundary'])
def test_digest_approval_does_not_bypass_trusted_code_scanning(tmp_path, change):
    root, _, _, new = prepare(tmp_path, bad_fingerprint=change == 'fingerprint')
    reviewed = commit(root)
    apply_candidate(root, new)
    if change == 'source':
        (root / SOURCE).write_text(TEXT.replace('(1,)', '(2,)'))
    elif change == 'boundary':
        (root / 'service.py').write_text('import psycopg\n')
    # 修改工作树扫描器不能覆盖来自可信基准的旧版扫描算法。
    (root / 'tools/ci/storage_access/__init__.py').write_text('def scan(*args, **kwargs):\n return []\n')
    result = run(root, reviewed)
    assert result.returncode == 1
    assert ('special-sql' in result.stdout) if change != 'boundary' else ('database' in result.stdout)


def test_used_approval_cannot_authorize_reverse_or_later_transition(tmp_path):
    root, _, old, new = prepare(tmp_path)
    reviewed = commit(root)
    apply_candidate(root, new)
    assert run(root, reviewed).returncode == 0
    applied = commit(root)  # 故意保留已用摘要，验证起始摘要阻止过期复用。
    for candidate in (old, new + b' '):
        (root / REGISTRY).write_bytes(candidate)
        assert run(root, applied).returncode == 2
