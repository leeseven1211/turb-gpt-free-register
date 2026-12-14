"""数据库 CLI 绕行与工作树双公开目录的独立回归。"""
from __future__ import annotations

import json

import pytest

from tests.architecture.test_storage_access import invoke, write
from tests.architecture.test_storage_access_ci import commit, repository, run
from tools.ci.storage_access import scan
from tools.ci.storage_access.api_catalog import CatalogError
from tools.ci.storage_access.contracts import load_apis


@pytest.mark.parametrize("source", [
    "import subprocess\nsubprocess.run(['psql', '-f', path], check=True)",
    "import subprocess as sp\nsp.Popen(['/usr/local/bin/pg_dump', database])",
    "from subprocess import check_call as launch\nlaunch(('pg_restore', file))",
    "import subprocess\nprogram = 'psql'\ncommand = [program, '-f', path]\nsubprocess.run(command)",
    "import subprocess\nbase = ['pg_dump']\ncommand = base + ['--schema-only']\nsubprocess.run(command)",
    "import subprocess\nbase = ['pg_restore']\nsubprocess.run([*base, path])",
    "import subprocess\ncommand = 'psql -f input.sql'\nsubprocess.run(command, shell=True)",
    "import subprocess\nsubprocess.run(args=['psql', '-f', path])",
    "import subprocess\nsubprocess.run(['ignored'], executable='/usr/bin/psql')",
    "import subprocess\nsubprocess.call(['psql', '--version'])",
    "import subprocess\nsubprocess.run(['/bin/sh', '-c', 'psql -f input.sql'])",
    "import subprocess\nsubprocess.run(['/bin/bash', '-lc', 'echo start && /usr/bin/pg_dump app'])",
    "import subprocess\nsubprocess.run(['env', 'PGHOST=localhost', '/usr/bin/psql'])",
    "import subprocess\nsubprocess.run(['sudo', '-u', 'postgres', 'pg_restore', path])",
    "import subprocess\nsubprocess.run(['timeout', '10', 'psql'])",
    "import subprocess\nsubprocess.run('echo ready; psql -f input.sql', shell=True)",
    "import subprocess\nsubprocess.run('PSQL=/usr/bin/psql; \"$PSQL\" -f input.sql', shell=True)",
    "import subprocess\nsubprocess.run('echo ready | pg_dump app', shell=True)",
    "import subprocess\nsubprocess.run('echo $(psql -f input.sql)', shell=True)",
    "import subprocess\nsubprocess.run('echo \"$(psql -f input.sql)\"', shell=True)",
    "import subprocess\nsubprocess.run('echo `pg_dump app`', shell=True)",
    "import subprocess\nsubprocess.run('echo ready\\npsql -f input.sql', shell=True)",
    "import subprocess\nsubprocess.run('if psql -f input.sql; then echo done; fi', shell=True)",
    "import subprocess\nsubprocess.run('export PSQL=psql; $PSQL -f input.sql', shell=True)",
    "import subprocess\nsubprocess.run(['sudo', '-S', 'psql'])",
    "import subprocess\nsubprocess.run(['env', '-S', 'psql -f input.sql'])",
    "import subprocess\nsubprocess.run(['psql -f input.sql'], shell=True)",
    "import subprocess\nsubprocess.run(['ignored', '-c', 'pg_dump app'], executable='/bin/sh')",
    "import os\nos.system('/usr/bin/psql -f input.sql')",
    "from os import popen as launch\nlaunch('pg_dump app')",
    "import os\nos.execvp('/usr/bin/psql', ['psql', '-f', path])",
    "import os\nos.execv('/bin/sh', ['sh', '-c', 'psql -f input.sql'])",
    "import os\nos.posix_spawn('/usr/bin/psql', ['psql', '-f', path], {})",
    "import os\nos.spawnv(os.P_WAIT, '/usr/bin/pg_restore', ['pg_restore', path])",
    "import asyncio\nasyncio.create_subprocess_exec('psql', '-f', path)",
    "import asyncio as aio\naio.create_subprocess_shell('pg_dump app')",
    "import subprocess\nfrom pathlib import Path\nprogram = Path('/usr/bin') / 'psql'\nsubprocess.run([program, '-f', path])",
    "import subprocess\nimport shlex\ncommand = shlex.split('pg_dump --schema-only')\nsubprocess.run(command)",
    "import subprocess\nprogram = 'pg_' + 'dump'\nsubprocess.check_output([program])",
    "import subprocess\nprogram = '/usr/bin/psql'\nsubprocess.getoutput(f'{program} -f {path}')",
    "import subprocess\nprogram = 'echo'\ndef launch(program):\n program = 'psql'\n subprocess.run([program])",
])
def test_real_process_launches_database_cli(tmp_path, source):
    write(tmp_path, source)
    assert "external-database" in {item.rule for item in scan(tmp_path)}


@pytest.mark.parametrize("source", [
    "import subprocess\nsubprocess.run(['echo', 'psql', '-f', path], check=True)",
    "import subprocess\nsubprocess.run(['git', 'show', 'pg_dump'])",
    "import subprocess\nsubprocess.run(['python', '-c', \"print('psql')\"])",
    "import subprocess\nsubprocess.run('echo psql -f input.sql', shell=True)",
    "import subprocess\nsubprocess.run('echo ready && printf pg_restore', shell=True)",
    "import subprocess\nsubprocess.run(['/bin/sh', '-c', 'echo psql'])",
    "import subprocess\nsubprocess.run(['env', 'PSQL=psql', 'echo', 'ready'])",
    "import subprocess\nsubprocess.run(['timeout', '10', 'echo', 'psql'])",
    "import subprocess\nsubprocess.run(['command', '-v', 'psql'])",
    "import subprocess\nsubprocess.run(\"echo '$(psql)'\", shell=True)",
    "import subprocess\nsubprocess.run(\"echo '`psql`'\", shell=True)",
    "import subprocess\nsubprocess.run(['cat', '/usr/bin/psql'])",
    "import subprocess\nsubprocess.run(['pg_dump_notes'])",
    "import subprocess\nsubprocess.run(['echo'], executable='/usr/bin/printf')",
    "import subprocess\nsubprocess.run(['echo', 'psql -f input.sql'], shell=True)",
    "import os\nos.system('echo pg_dump')",
    "import asyncio\nasyncio.create_subprocess_exec('echo', 'psql')",
    "program = 'psql'\nnotes = ['pg_dump', 'pg_restore']",
    "class Tool:\n def run(self, command):\n  return command\nTool().run(['psql'])",
    "import subprocess\nprogram = 'psql'\ndef launch(program):\n subprocess.run([program])",
])
def test_non_database_commands_and_data_are_not_process_access(tmp_path, source):
    write(tmp_path, source)
    assert scan(tmp_path) == []


def catalogs(root, modules=None):
    folder = root / "tools/ci/storage_access"
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("reviewed_api.json", "public_api.json"):
        (folder / name).write_text(json.dumps({"version": 1, "modules": modules or {}}))
    return folder


@pytest.mark.parametrize("missing", ["public_api.json", "reviewed_api.json", "both"])
@pytest.mark.parametrize("introduction", [True, False])
def test_trusted_ci_rejects_missing_worktree_catalogs(tmp_path, missing, introduction):
    root, base = repository(tmp_path)
    if not introduction:
        base = commit(root)
    folder = root / "tools/ci/storage_access"
    names = ("public_api.json", "reviewed_api.json") if missing == "both" else (missing,)
    for name in names:
        (folder / name).unlink()
    result = run(root, base)
    assert result.returncode == 2
    assert "工作树缺少公开 API 目录" in result.stderr


@pytest.mark.parametrize("missing", ["public_api.json", "reviewed_api.json", "both"])
def test_cli_requires_catalogs_even_for_unmarked_root(tmp_path, missing):
    folder = catalogs(tmp_path)
    names = ("public_api.json", "reviewed_api.json") if missing == "both" else (missing,)
    for name in names:
        (folder / name).unlink()
    assert invoke(tmp_path).returncode == 2


@pytest.mark.parametrize("marker", [".git", "AGENTS.md", "pyproject.toml", "tools/ci/check_storage_access.py"])
def test_python_scan_of_project_cannot_use_fixture_fallback(tmp_path, marker):
    write(tmp_path, "", marker)
    with pytest.raises(CatalogError, match="工作树缺少公开 API 目录"):
        scan(tmp_path)


def test_ci_compares_catalog_and_rechecks_worktree_source(tmp_path):
    root, _ = repository(tmp_path)
    write(root, "def read():\n return {}\n", "core/storage/sample.py")
    folder = catalogs(root, {"core.storage.sample": ["read"]})
    base = commit(root)
    (folder / "public_api.json").write_text('{"modules": {}}')
    assert "已审查目录不一致" in run(root, base).stderr
    catalogs(root, {"core.storage.sample": ["read"]})
    write(root, "def other():\n return {}\n", "core/storage/sample.py")
    result = run(root, base)
    assert result.returncode == 2
    assert "符号不存在" in result.stderr


def test_offline_ast_fixtures_keep_source_validation_and_default_catalog(tmp_path):
    assert load_apis(tmp_path)
    write(tmp_path, "def read():\n return {}\n", "core/storage/sample.py")
    folder = catalogs(tmp_path, {"core.storage.sample": ["read"]})
    (folder / "reviewed_api.json").unlink()
    assert load_apis(tmp_path) == {"core.storage.sample": ["read"]}
    write(tmp_path, "def other():\n return {}\n", "core/storage/sample.py")
    with pytest.raises(CatalogError, match="符号不存在"):
        scan(tmp_path)
