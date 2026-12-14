"""部署载荷与测试入口在旧版本环境的数据库边界。"""
import ast
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_remote_payload_carries_standalone_probe(monkeypatch, capsys):
    from tools import deploy
    import json
    seen = []
    monkeypatch.setattr(deploy.subprocess, "run", lambda *a, **kw: seen.append(kw) or SimpleNamespace(
        returncode=0, stdout="", stderr=""))
    args = deploy.parser().parse_args(["oracle"])
    assert deploy.dispatch_oracle(args) == 0
    source = json.loads(seen[0]["input"])["storage_probe"]
    assert "def connected_identity" in source
    assert "from core.storage.maintenance" not in source


def test_probe_timeout_is_safe_failure(tmp_path, monkeypatch):
    from tools import deploy_oracle
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("probe", 45)
    monkeypatch.setattr(deploy_oracle.subprocess, "run", timeout)
    with pytest.raises(deploy_oracle.DeployError, match="idle_database_probe_failed"):
        deploy_oracle._idle_probe(tmp_path, ("python", {}))


def test_invalid_database_is_rejected_before_loading_probe(monkeypatch):
    from tools import test_isolated
    calls = []
    monkeypatch.setattr(test_isolated, "_probe_database", lambda env: calls.append(env))
    assert test_isolated.main(["--database-url", "postgresql://test@127.0.0.1/turb_console"]) == 2
    assert calls == []


@pytest.mark.parametrize("path", ["tools/check_runtime.py", "tools/deploy_diagnostics.py",
                                  "tools/deploy_oracle.py", "tools/test_isolated.py"])
def test_tool_does_not_execute_database_statements(path):
    tree = ast.parse((ROOT / path).read_text())
    assert not [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute) and node.func.attr in {"execute", "executemany", "cursor"}]


def test_remote_bundle_runs_preview_with_legacy_checkout(tmp_path):
    """旧 checkout 没有新工具或探针时，实际载入发送的模块并完成预览。"""
    import json
    import os
    import shlex
    import sys
    from tools import deploy
    from tools.deploy_transport import oracle_payload

    target = tmp_path / "old"
    target.mkdir()
    for relative in ("tools", "core", "core/runtime"):
        directory = target / relative
        directory.mkdir(exist_ok=True)
        (directory / "__init__.py").write_text("")
    (target / "tools/deploy.py").write_text("raise AssertionError('不能加载旧工具')")
    (target / "tools/deploy_oracle.py").write_text("raise AssertionError('不能加载旧工具')")
    (target / "core/runtime/role_launcher.py").write_text("def inspect_process(pid): return None\n")
    subprocess.run(["git", "init", "-q", str(target)], check=True)
    subprocess.run(["git", "-C", str(target), "-c", "user.name=测试", "-c", "user.email=test@example.invalid",
                    "commit", "--allow-empty", "-qm", "test: 旧版本"], check=True)
    binaries = tmp_path / "bin"
    binaries.mkdir()
    manager = binaries / "systemctl"
    manager.write_text("#!/bin/sh\ncase \"$*\" in *MainPID*) echo 0;; *) echo not-found;; esac\n")
    manager.chmod(0o755)
    arguments = ["oracle", "--on-host", "--source", str(target)]
    command = shlex.split(deploy.remote_command("oracle", str(target), arguments)[-1])
    result = subprocess.run([sys.executable, *command[1:]], input=json.dumps(oracle_payload()),
                            capture_output=True, text=True, cwd=tmp_path,
                            env={**os.environ, "PYTHONPATH": "", "PATH": str(binaries) + os.pathsep + os.environ["PATH"]})
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["target"] == "oracle" and report["preview"] is True
    assert report["topology"] == "combined" and report["action"] == "restart"
    assert not (target / "core/storage").exists()
    assert not (target / "tools/deploy_oracle_drain.py").exists()


def test_local_migration_uses_current_helper_with_legacy_target(tmp_path):
    from tests.tools.test_deploy_diagnostics import _fixture
    from tools.deploy_diagnostics import migrate_release
    target, roles, migrations = _fixture(tmp_path)
    (target / "tools/deploy_diagnostics.py").write_text("raise AssertionError('旧 helper 不接受新载荷')\n")
    assert set(migrate_release(target, roles, timeout=30)) == {"v5", "v6", "indexes"}
    assert len((target / "calls").read_text().splitlines()) == len(migrations) * 2


def test_extracted_deployment_helpers_keep_static_classification():
    from tools import deploy, deploy_oracle
    for path in ("tools/deploy_oracle_drain.py", "tools/deploy_local_execute.py", "tools/deploy_transport.py"):
        assert deploy.classify_changes([path], fixed_release=False) == "noop"
        assert deploy_oracle._no_restart_path(path)


def test_direct_deploy_entrypoint_loads_helpers_without_pythonpath(tmp_path):
    import os
    import sys
    result = subprocess.run([sys.executable, "-B", str(ROOT / "tools/deploy.py"), "--help"], cwd=tmp_path,
                            env={**os.environ, "PYTHONPATH": ""}, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "--on-host" not in result.stdout
