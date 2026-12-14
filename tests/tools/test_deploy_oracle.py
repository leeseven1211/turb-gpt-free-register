"""Oracle 部署引擎的定向回归测试。"""
from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

from tools import deploy_oracle


def test_restore_old_tree_preserves_history_and_creates_a_verified_recovery_commit(tmp_path):
    def git(*arguments):
        return subprocess.check_output(["git", "-C", str(tmp_path), *arguments], text=True).strip()

    git("init", "-q")
    git("config", "user.name", "部署测试")
    git("config", "user.email", "deploy-test@example.invalid")
    git("config", "commit.gpgsign", "false")
    git("config", "core.hooksPath", "/dev/null")
    code = tmp_path / "web.py"
    code.write_text("旧版")
    git("add", ".")
    git("commit", "-qm", "feat: 旧版")
    old = git("rev-parse", "HEAD")
    code.write_text("新版")
    git("add", ".")
    git("commit", "-qm", "feat: 新版")
    target = git("rev-parse", "HEAD")

    restored = deploy_oracle._restore_old_tree(source=tmp_path, old_commit=old, target=target)

    assert restored not in (None, old, target)
    assert git("rev-parse", "HEAD^") == target
    assert git("rev-parse", "HEAD^{tree}") == git("rev-parse", f"{old}^{{tree}}")
    assert code.read_text() == "旧版"
    assert git("status", "--porcelain") == ""


def test_deploy_oracle_rejects_dirty_tree_before_service_control(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    calls: list[tuple[str, ...]] = []

    def fake_git(_source: Path, *args: str) -> str:
        calls.append(args)
        if args == ("status", "--porcelain", "--untracked-files=all"):
            return " M web.py"
        raise AssertionError(f"不应读取脏树之后的 Git 状态: {args}")

    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(
        deploy_oracle,
        "_systemctl",
        lambda *args, **kwargs: pytest.fail("脏树不应操作 systemd"),
    )

    with pytest.raises(deploy_oracle.DeployError, match="dirty_worktree"):
        deploy_oracle.deploy_oracle(
            source=source,
            revision="target",
            receipt_dir=tmp_path / "receipt",
        )

    assert calls == [("status", "--porcelain", "--untracked-files=all")]


def test_deploy_oracle_rejects_non_fast_forward_before_service_control(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    calls: list[tuple[str, ...]] = []

    def fake_git(_source: Path, *args: str) -> str:
        calls.append(args)
        if args == ("status", "--porcelain", "--untracked-files=all"):
            return ""
        if args == ("rev-parse", "HEAD"):
            return "old-full"
        if args == ("rev-parse", "--verify", "target^{commit}"):
            return "target-full"
        if args == ("merge-base", "--is-ancestor", "HEAD", "target-full"):
            raise deploy_oracle.DeployOracleError("不是祖先", "not_fast_forward")
        raise AssertionError(f"非快进检查不应继续: {args}")

    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(
        deploy_oracle,
        "_systemctl",
        lambda *args, **kwargs: pytest.fail("非快进目标不应操作 systemd"),
    )

    with pytest.raises(deploy_oracle.DeployOracleError) as caught:
        deploy_oracle.deploy_oracle(
            source=source,
            revision="target",
            receipt_dir=tmp_path / "receipt",
        )

    assert caught.value.code == "not_fast_forward"
    assert not any(call[:1] == ("merge",) for call in calls)


def test_deploy_oracle_static_change_merges_without_restart(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    events: list[tuple[str, ...]] = []

    def fake_git(_source: Path, *args: str) -> str:
        if args == ("rev-parse", "--verify", "target^{commit}"):
            return "target-full"
        if args == ("rev-parse", "HEAD"):
            return "old-full"
        if args == ("status", "--porcelain", "--untracked-files=all"):
            return ""
        if args == ("merge-base", "--is-ancestor", "HEAD", "target-full"):
            return ""
        if args == ("diff", "--name-only", "HEAD", "target-full"):
            return "webui/static/app.js\ndocs/deploy.md\n"
        if args == ("merge", "--ff-only", "target-full"):
            events.append(args)
            return ""
        raise AssertionError(f"未覆盖的 Git 调用: {args}")

    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(
        deploy_oracle,
        "_systemctl",
        lambda *args, **kwargs: pytest.fail("静态部署不应重启服务"),
    )
    monkeypatch.setattr(
        deploy_oracle,
        "_service_health",
        lambda **kwargs: {"healthz": 200, "readyz": 200, "login": 200},
    )

    result = deploy_oracle.deploy_oracle(
        source=source,
        revision="target",
        receipt_dir=tmp_path / "receipt",
        action="static",
    )

    assert events == [("merge", "--ff-only", "target-full")]
    assert result["action"] == "static"
    assert result["restarted"] is False
    assert "backend_commit" not in result
    assert result["http"] == {
        "ok": True,
        "paths": ["/healthz", "/readyz", "/login"],
    }


def test_deploy_oracle_start_failure_attempts_service_recovery_without_revert(
    tmp_path, monkeypatch
):
    source = tmp_path / "source"
    source.mkdir()
    systemd_calls: list[tuple[str, ...]] = []
    git_calls: list[tuple[str, ...]] = []
    starts = iter([True, False, False])
    merged = False

    def fake_git(_source: Path, *args: str) -> str:
        nonlocal merged
        git_calls.append(args)
        if args == ("rev-parse", "--verify", "target^{commit}"):
            return "target-full"
        if args == ("rev-parse", "HEAD"):
            return "target-full" if merged else "old-full"
        if args == ("status", "--porcelain", "--untracked-files=all"):
            return ""
        if args == ("merge-base", "--is-ancestor", "HEAD", "target-full"):
            return ""
        if args == ("diff", "--name-only", "HEAD", "target-full"):
            return "web.py\n"
        if args == ("merge", "--ff-only", "target-full"):
            merged = True
            return ""
        raise AssertionError(f"未覆盖的 Git 调用: {args}")

    def fake_systemctl(*args: str, **kwargs) -> str:
        systemd_calls.append(args)
        if args[:1] == ("start",):
            if next(starts):
                return ""
            raise deploy_oracle.DeployError("启动失败")
        return ""

    monkeypatch.setattr(deploy_oracle, "_running_roles", lambda *args: {"worker": (), "web": ()})
    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(deploy_oracle, "_systemctl", fake_systemctl)
    monkeypatch.setattr(
        deploy_oracle,
        "_service_state",
        lambda: {"MainPID": "123", "Result": "success", "ExecMainStatus": "0"},
    )
    monkeypatch.setattr(deploy_oracle, "_require_idle", lambda *args: {})
    monkeypatch.setattr(deploy_oracle, "_stop_and_verify", lambda **kwargs: None)
    monkeypatch.setattr(
        deploy_oracle,
        "_start_and_verify",
        lambda **kwargs: (_ for _ in ()).throw(
            deploy_oracle.DeployError("健康检查失败", "service_not_ready")
        ),
    )

    with pytest.raises(deploy_oracle.DeployError, match="service_not_ready"):
        deploy_oracle.deploy_oracle(
            source=source,
            revision="target",
            receipt_dir=tmp_path / "receipt",
        )

    assert ("merge", "--ff-only", "target-full") in git_calls
    assert all(call[:1] != ("revert",) for call in git_calls)
    assert systemd_calls == [("start", deploy_oracle.SERVICE_NAME)]


def test_detect_topology_rejects_half_installed_split_services(monkeypatch):
    def fake_run(cmd, **_kwargs):
        unit = cmd[2]
        value = "loaded\n" if unit == deploy_oracle.WEB_SERVICE_NAME else "not-found\n"
        return subprocess.CompletedProcess(cmd, 0, stdout=value, stderr="")

    monkeypatch.setattr(deploy_oracle.subprocess, "run", fake_run)
    with pytest.raises(deploy_oracle.DeployOracleError, match="oracle_split_services_incomplete"):
        deploy_oracle._detect_topology()


def test_deploy_oracle_split_stops_web_then_worker_and_starts_worker_then_web(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    systemd_calls: list[tuple[str, ...]] = []
    merged = False

    def fake_git(_source: Path, *args: str) -> str:
        nonlocal merged
        if args == ("rev-parse", "--verify", "target^{commit}"):
            return "target-full"
        if args == ("rev-parse", "HEAD"):
            return "target-full" if merged else "old-full"
        if args == ("status", "--porcelain", "--untracked-files=all"):
            return ""
        if args == ("merge-base", "--is-ancestor", "HEAD", "target-full"):
            return ""
        if args == ("diff", "--name-only", "HEAD", "target-full"):
            return "web.py\nworker.py\n"
        if args == ("merge", "--ff-only", "target-full"):
            merged = True
            helper = source / "tools" / "deploy_diagnostics.py"
            helper.parent.mkdir()
            helper.write_text("def migrate_release(root, roles, *, timeout):\n"
                              "    assert set(roles) == {'web', 'worker'}\n"
                              "    (root / 'migrated').touch()\n"
                              "    return {'v6': 'verified'}\n")
            return ""
        raise AssertionError(f"未覆盖的 Git 调用: {args}")

    running = {deploy_oracle.WEB_SERVICE_NAME: True, deploy_oracle.WORKER_SERVICE_NAME: True}

    def fake_systemctl(*args: str, **_kwargs) -> str:
        systemd_calls.append(args)
        if args[0] == "stop":
            running[args[1]] = False
            return ""
        if args[0] == "start":
            assert (source / "migrated").exists(), "Oracle 启动前必须加载目标 checkout 的迁移门禁"
            running[args[1]] = True
            return ""
        if args[0] == "cat":
            return f"[Unit] {args[1]}"
        raise AssertionError(f"未覆盖的 systemctl 调用: {args}")

    def fake_state(unit: str = deploy_oracle.SERVICE_NAME) -> dict[str, str]:
        if running.get(unit):
            pid = "202" if unit == deploy_oracle.WEB_SERVICE_NAME else "101"
            return {"MainPID": pid, "Result": "success", "ExecMainStatus": "0"}
        return {"MainPID": "0", "Result": "success", "ExecMainStatus": "0"}

    monkeypatch.setattr(deploy_oracle, "_running_roles", lambda *args: {"worker": (), "web": ()})
    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(deploy_oracle, "_unit_execution", lambda unit: ("/usr/bin/python3", {}), raising=False)
    monkeypatch.setattr(deploy_oracle, "_detect_topology", lambda: "split")
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(deploy_oracle, "_systemctl", fake_systemctl)
    monkeypatch.setattr(deploy_oracle, "_service_state", fake_state)
    monkeypatch.setattr(deploy_oracle, "_pid_exists", lambda _pid: False)
    monkeypatch.setattr(deploy_oracle, "_port_is_open", lambda: False)
    monkeypatch.setattr(deploy_oracle, "_wait_for_idle", lambda *args: {})
    monkeypatch.setattr(deploy_oracle, "_require_idle", lambda *args: {})
    monkeypatch.setattr(deploy_oracle, "_service_health", lambda **_kw: {"healthz": 200, "readyz": 200, "login": 200})
    monkeypatch.setattr(deploy_oracle, "_runtime_probe", lambda _s, exp, pid: {"pid": pid, "release": exp, "runtime": {"ok": True}})
    monkeypatch.setattr(deploy_oracle, "_web_process_probe", lambda _s, exp, pid: {"pid": pid, "release": exp})

    receipt = deploy_oracle.deploy_oracle(
        source=source,
        revision="target",
        receipt_dir=tmp_path / "receipt",
    )

    assert receipt["topology"] == "split"
    assert receipt["service_pid"] == 202
    assert receipt["worker_pid"] == 101
    assert systemd_calls == [
        ("stop", deploy_oracle.WEB_SERVICE_NAME),
        ("stop", deploy_oracle.WORKER_SERVICE_NAME),
        ("start", deploy_oracle.WORKER_SERVICE_NAME),
        ("start", deploy_oracle.WEB_SERVICE_NAME),
    ]


def test_deploy_oracle_split_start_failure_recovers_in_safe_order(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    actions: list[tuple[str, ...]] = []
    merged = False

    def fake_git(_source: Path, *args: str) -> str:
        nonlocal merged
        if args == ("rev-parse", "--verify", "target^{commit}"):
            return "target-full"
        if args == ("rev-parse", "HEAD"):
            return "target-full" if merged else "old-full"
        if args == ("status", "--porcelain", "--untracked-files=all"):
            return ""
        if args == ("merge-base", "--is-ancestor", "HEAD", "target-full"):
            return ""
        if args == ("diff", "--name-only", "HEAD", "target-full"):
            return "web.py\n"
        if args == ("merge", "--ff-only", "target-full"):
            merged = True
            return ""
        raise AssertionError(f"未覆盖的 Git 调用: {args}")

    monkeypatch.setattr(deploy_oracle, "_running_roles", lambda *args: {"worker": (), "web": ()})
    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(deploy_oracle, "_detect_topology", lambda: "split")
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(deploy_oracle, "_wait_for_idle", lambda *args: {})
    monkeypatch.setattr(deploy_oracle, "_require_idle", lambda *args: {})
    monkeypatch.setattr(
        deploy_oracle,
        "_stop_and_verify",
        lambda *, timeout, topology="combined": actions.append(("stop", topology)) or {},
    )

    def fake_start(*, source: Path, expected: str, timeout: float, topology: str = "combined") -> dict:
        actions.append(("start", topology, expected))
        if expected == "target-full":
            raise deploy_oracle.DeployError("Web 启动失败", "service_not_ready")
        return {"pid": 302, "worker_pid": 301, "roles": {}, "http": {"ok": True}, "runtime": {"ok": True}}

    monkeypatch.setattr(deploy_oracle, "_start_and_verify", fake_start)
    monkeypatch.setattr(deploy_oracle, "_restore_old_tree", lambda **_kw: "restored-full")

    with pytest.raises(deploy_oracle.DeployError, match="service_not_ready"):
        deploy_oracle.deploy_oracle(
            source=source,
            revision="target",
            receipt_dir=tmp_path / "receipt",
        )

    assert actions == [
        ("stop", "split"),
        ("start", "split", "target-full"),
        ("stop", "split"),
        ("start", "split", "restored-full"),
    ]


def test_web_process_probe_accepts_role_field_in_web_marker(tmp_path, monkeypatch):
    import json

    runtime_dir = tmp_path / "runtime"
    runtime_dir.mkdir()
    marker_path = runtime_dir / "web.json"
    proc_dir = tmp_path / "proc_202"
    proc_dir.mkdir()
    (proc_dir / "environ").write_bytes(
        f"TURB_RUNTIME_MODE=web\0TURB_INSTANCE_ID=oracle\0TURB_RUNTIME_DIR={runtime_dir}\0".encode()
    )
    source = tmp_path / "source"
    source.mkdir()
    (proc_dir / "cwd").symlink_to(source)

    real_path_cls = deploy_oracle.Path

    def fake_path(value):
        if str(value) == "/proc/202/environ":
            return proc_dir / "environ"
        if str(value) == "/proc/202/cwd":
            return proc_dir / "cwd"
        return real_path_cls(value)

    monkeypatch.setattr(deploy_oracle, "Path", fake_path)
    monkeypatch.setattr(deploy_oracle.os, "readlink", lambda _p: str(source))
    monkeypatch.setattr(deploy_oracle, "_git", lambda _s, *args: "a" * 40)
    monkeypatch.setattr(
        deploy_oracle.subprocess,
        "run",
        lambda cmd, **_kw: subprocess.CompletedProcess(cmd, 0, stdout="Wed Dec  2 04:59:31 2026\n", stderr=""),
    )

    marker_path.write_text(
        json.dumps({"pid": 202, "role": "web", "release": "a" * 40, "instance_id": "oracle"}),
        encoding="utf-8",
    )
    info = deploy_oracle._web_process_probe(source, "a" * 40, 202)
    assert info["pid"] == 202
    assert info["marker"]["role"] == "web"

    marker_path.write_text(
        json.dumps({"pid": 202, "role": "worker", "release": "a" * 40, "instance_id": "oracle"}),
        encoding="utf-8",
    )
    with pytest.raises(deploy_oracle.DeployError):
        deploy_oracle._web_process_probe(source, "a" * 40, 202)

    marker_path.write_text(
        json.dumps({"pid": 202, "role": "web", "release": "b" * 40, "instance_id": "oracle"}),
        encoding="utf-8",
    )
    with pytest.raises(deploy_oracle.DeployError):
        deploy_oracle._web_process_probe(source, "a" * 40, 202)


def test_service_environment_matches_unit_overrides_and_environment_files(tmp_path, monkeypatch):
    config = tmp_path / "env with spaces"
    config.write_text("DATABASE_URL=postgresql://local/fixture\nA='literal ${OTHER}'\n"
                      'SPACED= x "embedded"  value  \nESCAPED=one\\\ntwo\n'
                      'TWO="quoted\nlines"\n')
    props = {"Environment": ["OPERATION_TASK_DB_SCHEMA=test_role", "DATABASE_URL=old", "TO_REMOVE=1"],
             "EnvironmentFiles": [[str(config), False], [str(tmp_path / "optional"), True]],
             "ExecStart": [["/service/python", ["/service/python", "worker.py"]]],
             "UnsetEnvironment": ["TO_REMOVE"]}
    monkeypatch.setattr(deploy_oracle, "_unit_properties", lambda _unit: props, raising=False)
    assert hasattr(deploy_oracle, "_unit_execution"), "缺少 systemd 服务配置解析"
    interpreter, env = deploy_oracle._unit_execution("fixture.service")
    assert interpreter == "/service/python"
    assert env["DATABASE_URL"] == "postgresql://local/fixture"
    assert env["OPERATION_TASK_DB_SCHEMA"] == "test_role"
    assert env["A"] == "literal ${OTHER}" and env["ESCAPED"] == "onetwo"
    assert env["SPACED"] == 'x "embedded"  value' and env["TWO"] == "quoted\nlines"
    assert "TO_REMOVE" not in env


def test_service_environment_files_keep_escaped_space_and_expand_ordered_patterns(tmp_path, monkeypatch):
    (tmp_path / '10-env').write_text("DATABASE_URL=base\nLITERAL=unquoted\\ \n")
    (tmp_path / '20-env').write_text('DATABASE_URL="quoted"/db\n')
    props = {"EnvironmentFiles": [[str(tmp_path / "*-env"), False]], "ExecStart": [["/bin/python"]]}
    monkeypatch.setattr(deploy_oracle, "_unit_properties", lambda unit: props)
    _, values = deploy_oracle._unit_execution("worker.service")
    assert values["DATABASE_URL"] == "quoted/db" and values["LITERAL"] == "unquoted "


@pytest.mark.parametrize("previous,restored", [("old", None), ("target", "target")])
def test_migration_failure_never_starts_unverified_tree_if_restore_fails(tmp_path, monkeypatch, previous, restored):
    source = tmp_path
    current = [previous]

    def git(_source, *args):
        if args == ("rev-parse", "HEAD"):
            return current[0]
        if args[:2] == ("rev-parse", "--verify"):
            return "target"
        if args[0] == "merge":
            current[0] = "target"
        return ""
    starts = []
    monkeypatch.setattr(deploy_oracle, "_running_roles", lambda *args: {"worker": (), "web": ()})
    monkeypatch.setattr(deploy_oracle, "_git", git)
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(deploy_oracle, "_wait_for_idle", lambda *args: {})
    monkeypatch.setattr(deploy_oracle, "_require_idle", lambda *args: {})
    monkeypatch.setattr(deploy_oracle, "_stop_and_verify", lambda **kwargs: {})
    monkeypatch.setattr(deploy_oracle, "_migrate_target",
                        lambda *args: (_ for _ in ()).throw(deploy_oracle.DeployError("迁移失败", "diagnostic_migration_v6_verify_failed")))
    monkeypatch.setattr(deploy_oracle, "_restore_old_tree", lambda **kwargs: restored)
    monkeypatch.setattr(deploy_oracle, "_start_and_verify", lambda **kwargs: starts.append(kwargs["expected"]))
    with pytest.raises(deploy_oracle.DeployError, match="diagnostic_migration_v6_verify_failed"):
        deploy_oracle.deploy_oracle(source=source, revision="target", receipt_dir=tmp_path / "receipt", topology="split")
    assert starts == []


def test_drain_domain_mismatch_leaves_running_services_alone(tmp_path, monkeypatch):
    def git(source, *args):
        if args == ("rev-parse", "HEAD"):
            return "old"
        if args[:2] == ("rev-parse", "--verify"):
            return "target"
        return ""
    monkeypatch.setattr(deploy_oracle, "_running_roles", lambda *args: {"worker": (), "web": ()})
    monkeypatch.setattr(deploy_oracle, "_git", git)
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(deploy_oracle, "_wait_for_idle",
                        lambda *args: (_ for _ in ()).throw(deploy_oracle.DeployError("域不一致", "idle_role_domain_mismatch")))
    actions = []
    monkeypatch.setattr(deploy_oracle, "_start_and_verify", lambda **kwargs: actions.append("启动"))
    monkeypatch.setattr(deploy_oracle, "_stop_and_verify", lambda **kwargs: actions.append("停止"))
    with pytest.raises(deploy_oracle.DeployError, match="idle_role_domain_mismatch"):
        deploy_oracle.deploy_oracle(source=tmp_path, revision="target", receipt_dir=tmp_path / "receipt", topology="split")
    assert actions == []


def test_exported_manager_defaults_precede_unit_environment(tmp_path, monkeypatch):
    props = {"ManagerEnvironment": ["FIRST=manager", "DATABASE_URL=from-manager"],
             "Environment": ["FIRST=unit"], "ExecStart": [["/bin/python"]]}
    monkeypatch.setattr(deploy_oracle, "_unit_properties", lambda unit: props)
    _, env = deploy_oracle._unit_execution("worker.service")
    assert env["FIRST"] == "unit" and env["DATABASE_URL"] == "from-manager"


def test_existing_process_environment_controls_drain_after_unit_env_edit(tmp_path, monkeypatch):
    monkeypatch.setattr(deploy_oracle.subprocess, "run",
                        lambda *args, **kwargs: subprocess.CompletedProcess(args, 0, stdout="fixture start"))
    envfile = tmp_path / "new.env"
    envfile.write_text("DATABASE_URL=postgresql://new/private\n")
    monkeypatch.setattr(deploy_oracle, "_detect_topology", lambda: "split")
    for pid, role in ((741, "worker"), (742, "web")):
        process = tmp_path / "proc" / str(pid)
        process.mkdir(parents=True)
        (process / "cwd").symlink_to(tmp_path)
        (process / "cmdline").write_bytes(f"/service/python\0{role}.py\0".encode())
        (process / "environ").write_bytes(b"DATABASE_URL=postgresql://old/private\0")
    monkeypatch.setattr(deploy_oracle, "_PROC", tmp_path / "proc", raising=False)
    monkeypatch.setattr(deploy_oracle, "_process_start_ns", lambda process: 123)
    monkeypatch.setattr(deploy_oracle, "_unit_properties", lambda unit: {
        "MainPID": 741 if unit == deploy_oracle.WORKER_SERVICE_NAME else 742,
        "ExecStart": [["/service/python"]], "EnvironmentFiles": [[str(envfile), False]],
    })
    seen = []
    def probe(source, execution, expected=""):
        url = execution[1]["DATABASE_URL"]
        seen.append(url)
        if not expected:
            return "a" * 64
        active = {"running": 2} if "old" in url else {}
        return dict(operation_tasks=active, operation_runs=active, registration_jobs={}, registration_runs={},
                    permits=0, leases=0, resources=0)
    monkeypatch.setattr(deploy_oracle, "_idle_probe", probe)
    with pytest.raises(deploy_oracle.DeployError, match="active_work_present"):
        deploy_oracle._require_idle(tmp_path)
    assert seen == ["postgresql://old/private"] * 2


def test_edited_bootstrap_newer_than_main_process_is_not_drain_evidence(tmp_path, monkeypatch):
    monkeypatch.setattr(deploy_oracle.subprocess, "run",
                        lambda *args, **kwargs: subprocess.CompletedProcess(args, 0, stdout="fixture start"))
    env = tmp_path / "bootstrap.env"
    env.write_text("OPERATION_TASK_DB_SCHEMA=changed\n")
    process = tmp_path / "proc" / "741"
    process.mkdir(parents=True)
    (process / "cwd").symlink_to(tmp_path)
    (process / "cmdline").write_bytes(b"/service/python\0worker.py\0")
    (process / "environ").write_bytes(b"DATABASE_URL=postgresql://original/db\0TURB_BOOTSTRAP_ENV_FILE=" + str(env).encode())
    # 进程目录元数据可能晚于进程实际启动时间，不能替代内核记录的启动时刻。
    monkeypatch.setattr(deploy_oracle, "_PROC", tmp_path / "proc")
    monkeypatch.setattr(deploy_oracle, "_process_start_ns", lambda process: 1, raising=False)
    monkeypatch.setattr(deploy_oracle, "_unit_properties", lambda unit: {"MainPID": 741})
    with pytest.raises(deploy_oracle.DeployError, match="idle_running_environment_unverified"):
        deploy_oracle._running_execution(tmp_path, "worker.service")


def _precise_systemd_role_fixture(tmp_path, monkeypatch):
    import sys

    bootstrap, env = _bootstrap_role_fixture(tmp_path)
    bootstrap.write_text("TURB_DB_SCHEMA=old_main\nOPERATION_TASK_DB_SCHEMA=old_operations\n")
    env.pop("TURB_DB_SCHEMA")
    env.pop("OPERATION_TASK_DB_SCHEMA")
    process = tmp_path / "proc" / "742"
    process.mkdir(parents=True)
    (process / "cwd").symlink_to(tmp_path)
    (process / "cmdline").write_bytes(f"{sys.executable}\0web.py\0".encode())
    (process / "environ").write_bytes(b"\0".join(f"{key}={value}".encode() for key, value in env.items()))
    ctime = bootstrap.stat().st_ctime_ns
    kernel_start = [ctime - 7_000_000]
    props = {"MainPID": 742, "ExecMainPID": 742,
             "ExecMainStartTimestamp": (ctime + 817_000_000) // 1000 + 1,
             "ExecMainStartTimestampMonotonic": 1_000_000}
    monkeypatch.setattr(deploy_oracle, "_PROC", tmp_path / "proc")
    monkeypatch.setattr(deploy_oracle, "_process_start_ns", lambda process: kernel_start[0])
    monkeypatch.setattr(deploy_oracle, "_unit_properties", lambda unit: dict(props))
    monkeypatch.setattr(deploy_oracle.time, "time_ns", lambda: ctime + 2_000_000_000)
    monkeypatch.setattr(deploy_oracle.time, "monotonic_ns", lambda: 2_000_000_000)
    return bootstrap, kernel_start, props


def test_exact_systemd_start_accepts_bootstrap_between_coarse_and_actual_start(tmp_path, monkeypatch):
    bootstrap, kernel_start, props = _precise_systemd_role_fixture(tmp_path, monkeypatch)
    assert kernel_start[0] < bootstrap.stat().st_ctime_ns < props["ExecMainStartTimestamp"] * 1000

    _, captured = deploy_oracle._running_execution(tmp_path, deploy_oracle.WEB_SERVICE_NAME)

    assert captured["TURB_DB_SCHEMA"] == "old_main"
    assert captured["OPERATION_TASK_DB_SCHEMA"] == "old_operations"
    assert captured["PYTHON_DOTENV_DISABLED"] == "1"
    assert "TURB_BOOTSTRAP_ENV_FILE" not in captured


def test_exact_systemd_start_rejects_bootstrap_changed_after_start(tmp_path, monkeypatch):
    bootstrap, _, props = _precise_systemd_role_fixture(tmp_path, monkeypatch)
    props["ExecMainStartTimestamp"] = bootstrap.stat().st_ctime_ns // 1000 - 1
    with pytest.raises(deploy_oracle.DeployError, match="idle_running_environment_unverified"):
        deploy_oracle._running_execution(tmp_path, deploy_oracle.WEB_SERVICE_NAME)


@pytest.mark.parametrize("invalid", [
    {"ExecMainStartTimestamp": None}, {"ExecMainStartTimestamp": "1796558089694181"},
    {"ExecMainStartTimestamp": True}, {"ExecMainStartTimestamp": 0}, {"ExecMainStartTimestamp": -1},
    {"ExecMainStartTimestamp": 10**30}, {"ExecMainStartTimestampMonotonic": None},
    {"ExecMainStartTimestampMonotonic": "1000000"}, {"ExecMainStartTimestampMonotonic": True},
    {"ExecMainStartTimestampMonotonic": 0}, {"ExecMainStartTimestampMonotonic": 3_000_000},
    {"ExecMainPID": 741}, {"ExecMainPID": "742"},
])
def test_untrusted_systemd_start_keeps_conservative_bootstrap_rejection(tmp_path, monkeypatch, invalid):
    _, _, props = _precise_systemd_role_fixture(tmp_path, monkeypatch)
    props.update(invalid)
    with pytest.raises(deploy_oracle.DeployError, match="idle_running_environment_unverified"):
        deploy_oracle._running_execution(tmp_path, deploy_oracle.WEB_SERVICE_NAME)


@pytest.mark.parametrize("changed", ["MainPID", "ExecMainPID", "ExecMainStartTimestamp", "ExecMainStartTimestampMonotonic", "kernel_start"])
def test_drain_snapshot_rejects_process_identity_changes_during_capture(tmp_path, monkeypatch, changed):
    _, kernel_start, props = _precise_systemd_role_fixture(tmp_path, monkeypatch)
    # 旧时间路径同样可读取该文件，防止仅靠前置拒绝掩盖冻结后的身份竞态。
    kernel_start[0] = props["ExecMainStartTimestamp"] * 1000
    freeze = deploy_oracle._freeze_drain_environment

    def capture(*args):
        value = freeze(*args)
        if changed == "kernel_start":
            kernel_start[0] += 10_000_000
        else:
            props[changed] += 1
        return value

    monkeypatch.setattr(deploy_oracle, "_freeze_drain_environment", capture)
    with pytest.raises(deploy_oracle.DeployError, match="idle_running_environment_unverified"):
        deploy_oracle._running_execution(tmp_path, deploy_oracle.WEB_SERVICE_NAME)


@pytest.mark.parametrize("disabled", [False, True])
def test_fixed_startup_storage_allows_bootstrap_edits_and_freezes_drain(tmp_path, monkeypatch, disabled):
    import sys

    real_run = subprocess.run

    def run(command, **kwargs):
        if command[0] == "ps":
            return subprocess.CompletedProcess(command, 0, stdout="fixture start")
        return real_run(command, **kwargs)

    monkeypatch.setattr(deploy_oracle.subprocess, "run", run)
    bootstrap = tmp_path / "bootstrap.env"
    bootstrap.write_text("WEBUI_AUTH_CODE=changed\nOPERATION_TASK_DB_SCHEMA=next_start\n")
    startup = {
        "DATABASE_URL": "postgresql://fixture_user@original:5544/db?hostaddr=127.0.0.1",
        "TURB_DB_SCHEMA": "old_main",
        "OPERATION_TASK_DB_SCHEMA": "old_operations", "ACCOUNT_TASK_DB_SCHEMA": "old_accounts",
        "TURB_INSTANCE_ID": "fixture", "TURB_ALLOW_PRODUCTION_DB": "0",
        "TURB_BOOTSTRAP_ENV_FILE": str(bootstrap),
    }
    if disabled:
        startup["PYTHON_DOTENV_DISABLED"] = "true"
        # 禁用文件时，缺省 schema 本来就是启动事实，无需从文件补齐。
        startup.pop("ACCOUNT_TASK_DB_SCHEMA")
    process = tmp_path / "proc" / "741"
    process.mkdir(parents=True)
    (process / "cwd").symlink_to(tmp_path)
    (process / "cmdline").write_bytes(f"{sys.executable}\0worker.py\0".encode())
    (process / "environ").write_bytes(b"\0".join(f"{key}={value}".encode() for key, value in startup.items()))
    monkeypatch.setattr(deploy_oracle, "_PROC", tmp_path / "proc")
    monkeypatch.setattr(deploy_oracle, "_process_start_ns", lambda process: 1)
    monkeypatch.setattr(deploy_oracle, "_unit_properties", lambda unit: {"MainPID": 741})

    interpreter, captured = deploy_oracle._running_execution(tmp_path, "worker.service")

    assert interpreter == sys.executable
    assert captured["OPERATION_TASK_DB_SCHEMA"] == "old_operations"
    assert captured["PYTHON_DOTENV_DISABLED"] == "1"
    assert "TURB_BOOTSTRAP_ENV_FILE" not in captured
    assert captured["_TURB_DEPLOY_WORKER_PID"] == "741"
    assert captured["_TURB_DEPLOY_WORKER_START"] == "fixture start"


@pytest.mark.parametrize("changed_during_capture", [False, True])
def test_stable_bootstrap_is_captured_once_before_drain(tmp_path, monkeypatch, changed_during_capture):
    import json
    import sys

    bootstrap, _ = _bootstrap_role_fixture(tmp_path)
    bootstrap.write_text('TURB_DB_SCHEMA="old_main"\nOPERATION_TASK_DB_SCHEMA="${TURB_DB_SCHEMA}_ops"\n'
                         'TURB_INSTANCE_ID=fixture\nTURB_ALLOW_PRODUCTION_DB=0\n')
    process = tmp_path / "proc" / "741"
    process.mkdir(parents=True)
    (process / "cwd").symlink_to(tmp_path)
    (process / "cmdline").write_bytes(f"{sys.executable}\0worker.py\0".encode())
    (process / "environ").write_bytes(
        f"DATABASE_URL=postgresql://original/db\0TURB_BOOTSTRAP_ENV_FILE={bootstrap}\0".encode())
    monkeypatch.setattr(deploy_oracle, "_PROC", tmp_path / "proc")
    monkeypatch.setattr(deploy_oracle, "_process_start_ns", lambda process: bootstrap.stat().st_ctime_ns + 1)
    monkeypatch.setattr(deploy_oracle, "_unit_properties", lambda unit: {"MainPID": 741})
    real_run = subprocess.run

    def run(command, **kwargs):
        if command[0] == "ps":
            return subprocess.CompletedProcess(command, 0, stdout="fixture start")
        result = real_run(command, **kwargs)
        if changed_during_capture:
            bootstrap.write_text("OPERATION_TASK_DB_SCHEMA=raced\n")
        return result

    monkeypatch.setattr(deploy_oracle.subprocess, "run", run)
    if changed_during_capture:
        with pytest.raises(deploy_oracle.DeployError, match="idle_running_environment_unverified"):
            deploy_oracle._running_execution(tmp_path, "worker.service")
        return
    _, captured = deploy_oracle._running_execution(tmp_path, "worker.service")
    bootstrap.write_text("TURB_DB_SCHEMA=new_main\nOPERATION_TASK_DB_SCHEMA=new_operations\n")

    # 后续排空不会再依赖已经改变的文件；插值使用原角色环境与原 parser。
    assert captured["TURB_DB_SCHEMA"] == "old_main"
    assert captured["OPERATION_TASK_DB_SCHEMA"] == "old_main_ops"
    assert captured["TURB_INSTANCE_ID"] == "fixture"
    assert captured["TURB_ALLOW_PRODUCTION_DB"] == "0"
    assert captured["PYTHON_DOTENV_DISABLED"] == "1"
    assert "TURB_BOOTSTRAP_ENV_FILE" not in captured
    # 真正执行现役 env_loader 的 ensure_loaded；禁止新子进程回读修改后的文件。
    (tmp_path / ".env").write_text("OPERATION_TASK_DB_SCHEMA=wrong_default_file\n")
    program = (
        "import sys,json,os; sys.path.insert(0,'.'); "
        "from config.env_loader import ensure_loaded; ensure_loaded(); "
        "print(json.dumps([os.getenv('TURB_DB_SCHEMA'),os.getenv('OPERATION_TASK_DB_SCHEMA'),"
        "os.getenv('TURB_ALLOW_PRODUCTION_DB')]))"
    )
    result = real_run([sys.executable, "-I", "-B", "-c", program], cwd=tmp_path,
                      env=captured, capture_output=True, text=True, check=True, timeout=10)
    assert json.loads(result.stdout) == ["old_main", "old_main_ops", "0"]


def _bootstrap_role_fixture(tmp_path, runtime_values=None):
    import shutil

    config = tmp_path / "config"
    config.mkdir()
    (config / "__init__.py").touch()
    source = Path(__file__).resolve().parents[2]
    (config / "runtime.py").write_text((source / "config/runtime.py").read_text()
                                      + f"\ndef load_values(**kwargs): return {runtime_values!r}\n")
    for name in ("env_loader.py", "env_file.py", "env_values.py"):
        shutil.copyfile(source / "config" / name, config / name)
    bootstrap = tmp_path / "bootstrap.env"
    bootstrap.write_text("PGHOST=old-database.example\nPGPORT=5544\n"
                         "OPERATION_TASK_DB_SCHEMA=ignored_file_value\nTURB_ALLOW_PRODUCTION_DB=1\n")
    env = {
        "DATABASE_URL": "postgresql:///turb_fixture", "TURB_DB_SCHEMA": "test_permits",
        "OPERATION_TASK_DB_SCHEMA": "test_operations", "TURB_INSTANCE_ID": "fixture",
        "TURB_ALLOW_PRODUCTION_DB": "0", "TURB_BOOTSTRAP_ENV_FILE": str(bootstrap),
    }
    return bootstrap, env


@pytest.mark.parametrize("runtime_values,expected_pg", [
    (None, ("old-database.example", "5544")),
    ({}, (None, None)),
])
def test_stable_bootstrap_drain_matches_role_loader_libpq_defaults(tmp_path, monkeypatch, runtime_values, expected_pg):
    import json
    import sys

    bootstrap, env = _bootstrap_role_fixture(tmp_path, runtime_values)
    program = (
        "import sys,json,os; sys.path.insert(0,'.'); "
        "from config.env_loader import ensure_loaded; ensure_loaded(); "
        "print(json.dumps({k:os.getenv(k) for k in "
        "['PGHOST','PGPORT','DATABASE_URL','TURB_DB_SCHEMA','OPERATION_TASK_DB_SCHEMA','TURB_ALLOW_PRODUCTION_DB']}))"
    )

    def observed(environment):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", program], cwd=tmp_path,
                                env=environment, capture_output=True, text=True, check=True, timeout=10)
        return json.loads(result.stdout)

    normal = observed(env)
    assert (normal["PGHOST"], normal["PGPORT"]) == expected_pg
    captured = deploy_oracle._freeze_drain_environment(tmp_path, sys.executable, env,
                                                       bootstrap.stat().st_ctime_ns + 1)
    bootstrap.write_text("PGHOST=changed-database.example\nPGPORT=9999\n")
    assert observed(captured) == normal
    assert normal["TURB_ALLOW_PRODUCTION_DB"] == "0"
    assert normal["OPERATION_TASK_DB_SCHEMA"] == "test_operations"
    from core.storage import postgres
    with monkeypatch.context() as guarded:
        for key, value in captured.items():
            guarded.setenv(key, value)
        assert postgres.schema_name() == "test_permits"
        with pytest.raises(SystemExit, match="拒绝连接生产数据库"):
            postgres._guard_production_database("postgresql://fixture/turb_console")


@pytest.mark.parametrize("url,extra", [
    ("postgresql:///turb_fixture", {}),
    ("postgresql://fixture_user@original:5544/turb_fixture", {}),
    ("postgresql:///turb_fixture", {"PGHOST": "original", "PGHOSTADDR": "127.0.0.1",
        "PGPORT": "5544", "PGUSER": "fixture_user"}),
    ("postgresql:///?service=fixture", {"PGHOST": "original", "PGHOSTADDR": "127.0.0.1",
        "PGPORT": "5544", "PGUSER": "fixture_user", "PGDATABASE": "turb_fixture"}),
    ("host=first,second hostaddr=127.0.0.1,127.0.0.2 port=5544 user=fixture dbname=turb_fixture", {}),
])
def test_changed_bootstrap_cannot_fill_unfixed_libpq_identity(tmp_path, url, extra):
    import sys

    _, env = _bootstrap_role_fixture(tmp_path)
    env.update(DATABASE_URL=url, **extra)
    with pytest.raises(ValueError):
        deploy_oracle._freeze_drain_environment(tmp_path, sys.executable, env, 1)


def test_changed_bootstrap_allows_fixed_libpq_environment_without_service_fallback(tmp_path):
    import sys

    _, env = _bootstrap_role_fixture(tmp_path)
    env.update(PGHOST="original", PGHOSTADDR="127.0.0.1", PGPORT="5544",
               PGUSER="fixture_user", PGSERVICE="")
    captured = deploy_oracle._freeze_drain_environment(tmp_path, sys.executable, env, 1)
    assert all(captured[key] == env[key] for key in ("PGHOST", "PGHOSTADDR", "PGPORT", "PGUSER", "PGSERVICE"))
    assert captured["TURB_ALLOW_PRODUCTION_DB"] == "0"
    assert captured["OPERATION_TASK_DB_SCHEMA"] == "test_operations"


def test_changed_bootstrap_allows_fixed_service_file_selection(tmp_path):
    import sys

    _, env = _bootstrap_role_fixture(tmp_path)
    env.update(DATABASE_URL="postgresql:///?service=fixture", PGDATABASE="turb_fixture", PGHOST="original",
               PGHOSTADDR="127.0.0.1", PGPORT="5544", PGUSER="fixture_user",
               PGSERVICEFILE=str(tmp_path / "original-service.conf"), PGSYSCONFDIR=str(tmp_path / "original-system"))
    captured = deploy_oracle._freeze_drain_environment(tmp_path, sys.executable, env, 1)
    assert captured["PGSERVICEFILE"] == env["PGSERVICEFILE"]
    assert captured["PGSYSCONFDIR"] == env["PGSYSCONFDIR"]
