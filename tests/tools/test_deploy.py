"""统一部署入口的定向回归，不连接数据库或操作真实进程。"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/deploy.py"


def test_cli_help_is_read_only_and_available():
    result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "--apply" in result.stdout
    assert "--check" in result.stdout
    assert "--http-threads" in result.stdout


@pytest.mark.parametrize(
    ("arguments", "error"),
    [
        (["local", "--http-threads", "0"], "deployment_http_threads_invalid"),
        (["local", "--http-threads", "129"], "deployment_http_threads_invalid"),
        (["oracle", "--http-threads", "16"], "deployment_http_threads_local_only"),
    ],
)
def test_http_threads_rejects_invalid_scope_without_service_access(arguments, error, capsys):
    from tools import deploy

    assert deploy.main(arguments) == 1
    assert json.loads(capsys.readouterr().out)["error_code"] == error


def test_explicit_local_http_threads_plans_restart_even_without_code_changes(tmp_path, monkeypatch):
    from tools import deploy

    monkeypatch.setattr(deploy, "git", lambda *args: "" if args[1] in {"status", "diff"} else "a" * 40)
    monkeypatch.setattr(deploy, "local_layout", lambda: {"backend_commit": "a" * 40})
    args = deploy.parser().parse_args(["local", "--source", str(tmp_path), "--http-threads", "16"])
    plan = deploy.build_plan(args)
    assert plan["action"] == "restart"
    assert plan["http_threads"] == 16


def test_explicit_local_sentinel_binary_plans_restart_and_freezes_file_hashes(tmp_path, monkeypatch):
    import hashlib
    from tools import deploy

    binary = tmp_path / "sentinel-rs-v1"
    binary.write_bytes(b"fixture native binary")
    binary.chmod(0o700)
    monkeypatch.setattr(deploy, "git", lambda *args: "" if args[1] in {"status", "diff"} else "a" * 40)
    monkeypatch.setattr(deploy, "local_layout", lambda: {"backend_commit": "a" * 40})
    monkeypatch.setattr(deploy, "local_manager_hashes", lambda: {"web": "w" * 64, "worker": "k" * 64})
    args = deploy.parser().parse_args(["local", "--source", str(tmp_path), "--sentinel-binary", str(binary)])
    plan = deploy.build_plan(args)
    assert plan["action"] == "restart"
    assert plan["sentinel_binary"] == {
        "path": str(binary), "sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
    }
    assert plan["manager_sha256"] == {"web": "w" * 64, "worker": "k" * 64}


@pytest.mark.parametrize("arguments,error", [
    (["oracle", "--sentinel-binary", "/fixture/native"], "deployment_sentinel_binary_local_only"),
    (["local", "--check", "--sentinel-binary", "/fixture/native"], "deployment_sentinel_binary_check_conflict"),
])
def test_sentinel_binary_invalid_scope_never_accesses_services(arguments, error, capsys):
    from tools import deploy

    assert deploy.main(arguments) == 1
    assert json.loads(capsys.readouterr().out)["error_code"] == error


def test_execute_carries_preview_binary_and_original_hashes_to_local_cutover(tmp_path, monkeypatch):
    from tools import deploy, deploy_local, release

    prepared = tmp_path / "releases" / "prepared"
    prepared.mkdir(parents=True)
    (prepared / release.MANIFEST_NAME).write_text(json.dumps({"source_commit": "a" * 40}))
    selected = tmp_path / "native-artifact"
    selected.write_bytes(b"artifact")
    selected.chmod(0o700)
    arguments = deploy.parser().parse_args([
        "local", "--source", str(tmp_path), "--sentinel-binary", str(selected),
    ])
    plan = {
        "target": "local", "source_commit": "a" * 40, "checkout_commit": "a" * 40,
        "action": "restart", "running_release": str(tmp_path / "releases" / "old"),
        "sentinel_binary": {"path": str(selected), "sha256": "b" * 64},
        "manager_sha256": {"web": "c" * 64, "worker": "d" * 64},
    }
    seen = []
    monkeypatch.setattr(deploy, "git", lambda *args: "a" * 40)
    monkeypatch.setattr(release, "prepare_release", lambda *args: prepared)
    monkeypatch.setattr(deploy_local, "deploy_local", lambda **kw: seen.append(kw) or {"http": {"ok": True}})
    deploy.execute(arguments, plan)
    assert seen[0]["sentinel_binary"] == selected
    assert seen[0]["expected_sentinel_sha256"] == "b" * 64
    assert seen[0]["expected_manager_sha256"] == {"web": "c" * 64, "worker": "d" * 64}
    assert seen[0]["allow_same_release"] is True


@pytest.mark.parametrize(
    ("paths", "fixed_release", "expected"),
    [
        ([], True, "noop"),
        (["README.md", "tests/tools/test_deploy.py", "tools/deploy.py"], True, "noop"),
        (["webui/static/console/assets/index-12345678.js"], False, "static"),
        (["webui/static/console/assets/index-12345678.js"], True, "restart"),
        (["webui/static/console/assets/index-12345678.js", "core/accounts/plan.py"], False, "restart"),
        (["webui/templates/index.html"], False, "restart"),
        (["config/account.py"], False, "restart"),
    ],
)
def test_change_classification_preserves_hot_reload_boundaries(paths, fixed_release, expected):
    from tools.deploy import classify_changes

    assert classify_changes(paths, fixed_release=fixed_release) == expected


def test_remote_transport_keeps_shell_metacharacters_as_path_data():
    from tools.deploy import remote_command

    source = "/srv/apps/turb's $(touch /tmp/unwanted)"
    command = remote_command("oracle", source, ["oracle", "--on-host", "--source", source])
    import shlex

    argv = shlex.split(command[-1])
    assert argv[0] == source + "/.venv/bin/python"
    assert argv[-1] == source
    assert command[:2] == ["ssh", "-o"]


def test_noop_apply_does_not_import_or_run_cutover(tmp_path, monkeypatch):
    from tools import deploy

    result = {
        "target": "local", "source_commit": "a" * 40,
        "backend_commit": "b" * 40, "action": "noop", "changed_paths": ["README.md"],
    }
    monkeypatch.setattr(deploy, "build_plan", lambda args: result)
    monkeypatch.setattr(deploy, "verify_http", lambda *args, **kwargs: {"ok": True})
    assert deploy.main(["local", "--source", str(tmp_path), "--apply"]) == 0
    state = json.loads((tmp_path / "logs/run/deploy/local/last-success.json").read_text())
    assert state["backend_commit"] == "b" * 40
    assert state["action"] == "noop"


def test_dependency_probe_honors_target_platform_markers_and_missing_packages():
    from tools.deploy import DeployError, check_dependency_environment

    package = "turb-deploy-package-does-not-exist==1.0"
    check_dependency_environment(sys.executable, package + "; python_version < '1'")
    with pytest.raises(DeployError, match="deployment_dependency_environment_mismatch"):
        check_dependency_environment(sys.executable, package)


def test_previously_published_static_files_are_not_republished_as_new_changes(tmp_path, monkeypatch):
    from argparse import Namespace
    from tools import deploy

    def run_git(*arguments):
        return subprocess.check_output(["git", "-C", str(tmp_path), *arguments], text=True).strip()

    run_git("init", "-q")
    run_git("config", "user.name", "部署测试")
    run_git("config", "user.email", "deploy-test@example.invalid")
    run_git("config", "commit.gpgsign", "false")
    run_git("config", "core.hooksPath", "/dev/null")
    (tmp_path / "README.md").write_text("初版")
    run_git("add", ".")
    run_git("commit", "-qm", "docs: 初版")
    backend = run_git("rev-parse", "HEAD")
    (tmp_path / "webui/static").mkdir(parents=True)
    (tmp_path / "webui/static/app.js").write_text("console.log('更新')")
    run_git("add", ".")
    run_git("commit", "-qm", "feat: 静态更新")
    published = run_git("rev-parse", "HEAD")
    monkeypatch.setattr(deploy, "oracle_identity", lambda: {"pid": 123, "process_start": "同一进程"})
    monkeypatch.setattr(deploy, "read_state", lambda *args: {
        "pid": 123, "process_start": "同一进程", "backend_commit": backend, "source_commit": published,
    })
    plan = deploy.build_plan(Namespace(
        source=str(tmp_path), revision=None, target="oracle", restart=False,
    ))
    assert plan["action"] == "noop"
    assert plan["changed_paths"] == []
    assert plan["backend_commit"] == backend


def test_oracle_split_identity_reports_web_and_worker_roles(monkeypatch):
    from types import SimpleNamespace
    from tools import deploy, deploy_oracle

    monkeypatch.setattr(deploy_oracle, "_detect_topology", lambda: "split")
    monkeypatch.setattr(
        deploy,
        "_systemd_main_pid",
        lambda unit: 202 if unit == deploy_oracle.WEB_SERVICE_NAME else 101,
    )
    monkeypatch.setattr(
        "core.runtime.role_launcher.inspect_process",
        lambda pid: SimpleNamespace(process_start=f"start-{pid}"),
    )

    identity = deploy.oracle_identity()
    assert identity == {
        "topology": "split",
        "pid": 202,
        "process_start": "start-202",
        "roles": {
            "web": {"service": deploy_oracle.WEB_SERVICE_NAME, "pid": 202, "process_start": "start-202"},
            "worker": {"service": deploy_oracle.WORKER_SERVICE_NAME, "pid": 101, "process_start": "start-101"},
        },
    }


def test_oracle_split_plan_requires_both_web_and_worker_identities_to_match(tmp_path, monkeypatch):
    from argparse import Namespace
    from tools import deploy, deploy_oracle

    def run_git(*arguments):
        return subprocess.check_output(["git", "-C", str(tmp_path), *arguments], text=True).strip()

    run_git("init", "-q")
    run_git("config", "user.name", "部署测试")
    run_git("config", "user.email", "deploy-test@example.invalid")
    run_git("config", "commit.gpgsign", "false")
    run_git("config", "core.hooksPath", "/dev/null")
    (tmp_path / "README.md").write_text("初版")
    run_git("add", ".")
    run_git("commit", "-qm", "docs: 初版")
    commit = run_git("rev-parse", "HEAD")

    monkeypatch.setattr(
        deploy,
        "oracle_identity",
        lambda: {
            "topology": "split",
            "pid": 202,
            "process_start": "start-202",
            "roles": {
                "web": {"service": deploy_oracle.WEB_SERVICE_NAME, "pid": 202, "process_start": "start-202"},
                "worker": {"service": deploy_oracle.WORKER_SERVICE_NAME, "pid": 999, "process_start": "start-999"},
            },
        },
    )
    monkeypatch.setattr(
        deploy,
        "read_state",
        lambda *_args: {
            "backend_commit": commit,
            "source_commit": commit,
            "roles": {
                "web": {"pid": 202, "process_start": "start-202"},
                "worker": {"pid": 101, "process_start": "start-101"},
            },
        },
    )
    monkeypatch.setattr(
        deploy_oracle,
        "_runtime_probe",
        lambda *_args: (_ for _ in ()).throw(RuntimeError("probe unavailable")),
    )

    plan = deploy.build_plan(Namespace(
        source=str(tmp_path), revision=None, target="oracle", restart=False,
    ))
    assert plan["backend_commit"] is None
    assert plan["action"] == "restart"
