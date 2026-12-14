"""子工作树需同时具有Git登记、身份、忽略和未跟踪证据；普通新文件仍扫描。"""
import json
from subprocess import CompletedProcess

import pytest

from tools.ci.storage_access import scan
from tools.ci.storage_access.nested_checkouts import nested_checkouts


def fixture(tmp_path, monkeypatch, *, listed=True, tracked=False, ignored=True,
            identity=True, common=True, backlink=True, location=".worktrees/old"):
    root = tmp_path / 'repo'
    child = root / location
    child.mkdir(parents=True)
    (child / '.git').write_text('gitdir: arbitrary-marker\n')
    (child / 'bad.py').write_text('import psycopg\n')
    main_git = root / '.git'
    admin = main_git / 'worktrees/old'
    admin.mkdir(parents=True)
    (admin / 'gitdir').write_text(str(child / '.git' if backlink else root / 'elsewhere/.git'))
    catalog = root / 'tools/ci/storage_access'
    catalog.mkdir(parents=True)
    for name in ('public_api.json', 'reviewed_api.json'):
        (catalog / name).write_text(json.dumps({'version': 1, 'modules': {}}))
    calls = []

    def git(directory, *arguments):
        calls.append((directory, arguments))
        status, output = 0, b''
        if arguments[0] == 'rev-parse':
            if directory == root:
                output = f'{root}\n{main_git}\n{main_git}\n'.encode()
            else:
                actual = child if identity else root
                shared = main_git if common else tmp_path / 'other/.git'
                output = f'{actual}\n{shared}\n{admin}\n'.encode()
        elif arguments[:2] == ('worktree', 'list'):
            output = f'worktree {root}\0HEAD aaa\0\0'.encode()
            if listed:
                output += f'worktree {child}\0HEAD bbb\0branch refs/heads/old\0\0'.encode()
        elif arguments[0] == 'ls-files':
            output = b'.worktrees/old/tracked.py\0' if tracked else b''
        elif arguments[0] == 'check-ignore':
            status = 0 if ignored else 1
        else:
            raise AssertionError(arguments)
        return CompletedProcess(arguments, status, stdout=output, stderr=b'')

    monkeypatch.setattr('tools.ci.storage_access.nested_checkouts._git', git)
    return root, child, calls


def test_only_fully_verified_child_checkout_is_pruned(tmp_path, monkeypatch):
    root, child, calls = fixture(tmp_path, monkeypatch)
    assert nested_checkouts(root) == {child}
    assert scan(root) == []
    assert any(arguments[0] == 'ls-files' for _, arguments in calls)
    (root / 'new.py').write_text('import psycopg\n')
    assert any(row.path == 'new.py' for row in scan(root))
    assert all(not row.path.startswith('.worktrees/old/') for row in scan(root))


@pytest.mark.parametrize('changed', [
    {'listed': False}, {'tracked': True}, {'ignored': False},
    {'identity': False}, {'common': False}, {'backlink': False},
])
def test_directory_name_or_git_marker_cannot_skip_scan(tmp_path, monkeypatch, changed):
    root, child, _ = fixture(tmp_path, monkeypatch, **changed)
    assert nested_checkouts(root) == set()
    assert any(row.path == '.worktrees/old/bad.py' for row in scan(root))


def test_unregistered_sibling_is_still_scanned(tmp_path, monkeypatch):
    root, child, _ = fixture(tmp_path, monkeypatch)
    sibling = child.parent / 'fresh'
    sibling.mkdir()
    (sibling / '.git').write_text('gitdir: fake\n')
    (sibling / 'new.py').write_text('import psycopg\n')
    findings = scan(root)
    assert any(row.path == '.worktrees/fresh/new.py' for row in findings)
    assert all(not row.path.startswith('.worktrees/old/') for row in findings)


def test_git_failure_continues_scanning(tmp_path, monkeypatch):
    root, child, _ = fixture(tmp_path, monkeypatch)
    monkeypatch.setattr('tools.ci.storage_access.nested_checkouts._git',
                        lambda directory, *args: CompletedProcess(args, 1, stdout=b'', stderr=b''))
    assert nested_checkouts(root) == set()
    assert any(row.path == '.worktrees/old/bad.py' for row in scan(root))


def test_verified_checkout_under_storage_is_pruned_from_both_scanners(tmp_path, monkeypatch):
    root, child, _ = fixture(tmp_path, monkeypatch, location='core/storage/separate')
    (child / 'bad.py').write_text("def query(conn):\n    conn.execute('SELECT id FROM users')\n")
    assert nested_checkouts(root) == {child}
    assert scan(root) == []
    root, child, _ = fixture(tmp_path / 'other', monkeypatch, ignored=False,
                             location='core/storage/separate')
    (child / 'bad.py').write_text("def query(conn):\n    conn.execute('SELECT id FROM users')\n")
    assert any(row.path == 'core/storage/separate/bad.py' for row in scan(root))
