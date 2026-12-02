"""发布迁移门禁的离线测试，子进程只执行临时目录中的合成迁移。"""
import json
from pathlib import Path
import shutil
import sys

import pytest


_CONNECTED_FIXTURE = """
import os
from contextlib import nullcontext
from types import SimpleNamespace
class Endpoint:
    info = SimpleNamespace(host='/fixture/socket', port=5432)
    def execute(self, query):
        return self
    def fetchone(self):
        host = os.getenv('PGHOST') or os.getenv('PGSERVICE') or 'fixture'
        return ('fixture', host, int(os.getenv('PGPORT') or 5432), 123)
def connect_dedicated(url=None):
    return nullcontext(Endpoint())
"""


def _fixture(tmp_path):
    tool = Path(__file__).resolve().parents[2] / "tools" / "deploy_diagnostics.py"
    assert tool.exists(), "发布缺少目标版本的迁移门禁"
    target = tmp_path / "release"
    directory = target / "tools" / "migrations"
    directory.mkdir(parents=True)
    shutil.copyfile(tool, target / "tools" / tool.name)
    for package in ("config", "core", "core/storage", "core/storage/operations"):
        (target / package).mkdir(exist_ok=True)
        (target / package / "__init__.py").touch()
    (target / "config/env_loader.py").write_text("def ensure_loaded(): pass\n")
    (target / "core/storage/operations/permits.py").write_text("""
import hashlib, os
from types import SimpleNamespace
def _settlement_domain():
    url = os.getenv('DATABASE_URL','')
    config = [url, os.getenv('TURB_DB_SCHEMA','public'), os.getenv('OPERATION_TASK_DB_SCHEMA','')]
    return SimpleNamespace(database_url=url, domain_id=hashlib.sha256(repr(config).encode()).hexdigest())
""")
    (target / "core/storage/postgres.py").write_text(_CONNECTED_FIXTURE)
    migrations = ["migrate_operation_diagnostics", "migrate_operation_diagnostic_revisions", "migrate_operation_diagnostic_indexes"]
    for name in migrations:
        (directory / (name + ".py")).write_text("""
import json, os, sys
from pathlib import Path
stage = Path(__file__).stem + ' ' + sys.argv[1]
with Path('calls').open('a') as stream:
    print(stage, os.environ.get('TURB_ALLOW_PRODUCTION_DB', 'missing'), file=stream)
if os.environ.get('FAIL') == stage:
    sys.exit(os.environ['DATABASE_URL'])
print(json.dumps({'ready':True}))
""")
    environment = {"DATABASE_URL": "postgresql://private/fixture", "TURB_DB_SCHEMA": "test_deploy"}
    roles = {role: (sys.executable, dict(environment)) for role in ("worker", "web")}
    return target, roles, migrations


def test_release_migrations_apply_verify_in_service_environment(tmp_path, monkeypatch):
    target, roles, migrations = _fixture(tmp_path)
    from tools.deploy_diagnostics import migrate_release
    monkeypatch.setenv("TURB_ALLOW_PRODUCTION_DB", "1")
    result = migrate_release(target, roles, timeout=30)
    assert (target / "calls").read_text().splitlines() == [
        f"{name} --{action} missing" for name in migrations for action in ("apply", "verify")
    ]
    assert set(result) == {"v5", "v6", "indexes"}
    assert all(value == "verified" for value in result.values())


@pytest.mark.parametrize("key", ["DATABASE_URL", "TURB_DB_SCHEMA", "OPERATION_TASK_DB_SCHEMA"])
def test_different_storage_domains_do_not_start_writes(tmp_path, key):
    target, roles, _ = _fixture(tmp_path)
    from tools.deploy_diagnostics import migrate_release
    roles["web"][1][key] = "private-other-target"
    with pytest.raises(RuntimeError, match="diagnostic_migration_role_domain_mismatch") as caught:
        migrate_release(target, roles, timeout=10)
    assert "private" not in str(caught.value)
    assert not (target / "calls").exists()


def test_failed_verify_stops_later_migrations_without_private_output(tmp_path):
    target, roles, migrations = _fixture(tmp_path)
    from tools.deploy_diagnostics import migrate_release
    roles["worker"][1].update(FAIL=migrations[1] + " --verify", TURB_ALLOW_PRODUCTION_DB="1")
    with pytest.raises(RuntimeError, match="diagnostic_migration_v6_verify_failed") as caught:
        migrate_release(target, roles, timeout=10)
    assert "private" not in str(caught.value)
    assert (target / "calls").read_text().splitlines()[-1] == migrations[1] + " --verify 1"


def test_oracle_drain_uses_both_roles_and_actual_table_schemas(tmp_path, monkeypatch):
    from tools import deploy_oracle
    target, roles, _ = _fixture(tmp_path)
    for _, environment in roles.values():
        environment.update(OPERATION_TASK_DB_SCHEMA="test_operations", TURB_DB_SCHEMA="test_permits")
    (target / "core/storage/postgres.py").write_text("""
from pathlib import Path
from contextlib import nullcontext
class Connection:
    def execute(self, query, params=()):
        statement = query if isinstance(query, str) else query.as_string()
        self.current = statement
        if 'current_database()' in statement:
            return self
        with Path('reads').open('a') as out:
            print(statement, file=out)
        return self
    def fetchall(self): return [('running', 2)]
    def fetchone(self):
        return ('fixture','fixturehost',5432,123) if 'current_database()' in self.current else (3,)
def connect_dedicated(url=None): return nullcontext(Connection())
""")
    permits = target / "core/storage/operations/permits.py"
    permits.write_text(permits.read_text().replace("database_url=url,", "database_url=url, permit_schema=config[1], operation_schema=config[2],"))
    monkeypatch.setattr(deploy_oracle, "_detect_topology", lambda: "split")
    monkeypatch.setattr(deploy_oracle, "_running_roles", lambda source, topology: roles)
    assert (target / ".env").is_file() is False
    result = deploy_oracle._active_counts(target)
    assert result["permits"] == result["leases"] == result["resources"] == 3
    assert result["operation_tasks"] == {"running": 2}
    queries = (target / "reads").read_text()
    for table in ("registration_jobs", "registration_runs", "operation_execution_permits"):
        assert f'"test_permits"."{table}"' in queries
    for table in ("operation_tasks", "operation_runs", "account_operation_leases", "operation_resources"):
        assert f'"test_operations"."{table}"' in queries
    assert "READ ONLY" in queries
    roles["web"][1]["OPERATION_TASK_DB_SCHEMA"] = "changed"
    with pytest.raises(deploy_oracle.DeployError, match="role_domain_mismatch") as caught:
        deploy_oracle._active_counts(target)
    assert "private" not in str(caught.value)
    assert (target / "reads").read_text() == queries


def test_local_drain_detects_different_worker_domain_before_reading_counts(tmp_path, monkeypatch):
    from tools import deploy_local
    target, roles, _ = _fixture(tmp_path)
    roles["worker"][1]["OPERATION_TASK_DB_SCHEMA"] = "other"
    configs = {role: {"WorkingDirectory": str(target), "ProgramArguments": [interpreter],
                      "EnvironmentVariables": env} for role, (interpreter, env) in roles.items()}
    monkeypatch.setattr(deploy_local, "_launchd_environment", lambda _configs: {}, raising=False)
    with pytest.raises(deploy_local.DeployError, match="role_domain_mismatch"):
        deploy_local._idle_snapshot(configs, {"worker": {}})


def test_local_drain_reads_existing_worker_and_lease_counts_under_service_guard(tmp_path, monkeypatch):
    from tools import deploy_local
    target, roles, _ = _fixture(tmp_path)
    permits = target / "core/storage/operations/permits.py"
    permits.write_text(permits.read_text().replace("database_url=url,", "database_url=url, permit_schema=config[1], operation_schema=config[2],"))
    for _, environment in roles.values():
        environment.update(TURB_INSTANCE_ID="fixture", OPERATION_TASK_DB_SCHEMA="test_operations")
    (target / "core/storage/postgres.py").write_text(_CONNECTED_FIXTURE + """
import json
from pathlib import Path
class Connection:
    def cursor(self, *, row_factory): return nullcontext(self)
    def execute(self, query, params=()):
        self.query = query if isinstance(query, str) else query.as_string()
        with Path('reads').open('a') as out: print(self.query, file=out)
    def fetchone(self):
        if 'runtime_workers' in self.query:
            return {'pid':8, 'release':'sha', 'age':1, 'status':{'counts':json.loads(Path('counts').read_text())}}
        return {'n':0}
def connect_dedicated(url=None):
    return nullcontext(Endpoint() if url else Connection())
""")
    (target / "counts").write_text(json.dumps(dict.fromkeys(deploy_local.REQUIRED_COUNTS, 0)))
    configs = {role: {"WorkingDirectory": str(target), "ProgramArguments": [interpreter],
                      "EnvironmentVariables": env} for role, (interpreter, env) in roles.items()}
    monkeypatch.setattr(deploy_local, "_launchd_environment", lambda _configs: {})
    result = deploy_local._idle_snapshot(configs, {"worker": {"pid": 8, "release": "sha"}})
    assert result["idle"] and result["permits"] == result["leases"] == 0
    queries = (target / "reads").read_text()
    assert "BEGIN READ ONLY" in queries and '"test_deploy"."runtime_workers"' in queries
    assert '"test_deploy"."operation_execution_permits"' in queries
    assert '"test_operations"."account_operation_leases"' in queries


@pytest.mark.parametrize("key", ["PGHOST", "PGPORT", "PGSERVICE"])
def test_same_url_different_connected_postgres_rejected_before_migration(tmp_path, key):
    from tools.deploy_diagnostics import migrate_release
    target, roles, _ = _fixture(tmp_path)
    for role, (_, env) in roles.items():
        env.update(DATABASE_URL="postgresql:///fixture")
        env[key] = ("5433" if role == "worker" else "5434") if key == "PGPORT" else "private-" + role
    with pytest.raises(RuntimeError, match="role_domain_mismatch") as caught:
        migrate_release(target, roles, timeout=10)
    assert not (target / "calls").exists()
    assert "private" not in str(caught.value)


def test_oracle_rejects_worker_registered_to_another_backend_before_counting(tmp_path, monkeypatch):
    from tools import deploy_oracle
    target, roles, _ = _fixture(tmp_path)
    postgres = target / "core/storage/postgres.py"
    postgres.write_text(_CONNECTED_FIXTURE + """
class Registered(Endpoint):
    def execute(self, query, params=()):
        self.query = query if isinstance(query, str) else query.as_string()
        return self
    def fetchone(self):
        if 'runtime_workers' in self.query:
            return (123, 'past start')
        return super().fetchone()
    def fetchall(self):
        raise AssertionError('不应在错库执行排空计数')
def connect_dedicated(url=None): return nullcontext(Registered())
""")
    permits = target / "core/storage/operations/permits.py"
    permits.write_text(permits.read_text().replace("database_url=url,", "database_url=url, permit_schema=config[1], operation_schema=config[2],"))
    roles["worker"][1].update(_TURB_DEPLOY_WORKER_PID="123", _TURB_DEPLOY_WORKER_START="current start")
    monkeypatch.setattr(deploy_oracle, "_running_roles", lambda source, topology: roles)
    monkeypatch.setattr(deploy_oracle, "_detect_topology", lambda: "split")
    with pytest.raises(deploy_oracle.DeployError, match="idle_worker_identity_mismatch"):
        deploy_oracle._require_idle(target)
