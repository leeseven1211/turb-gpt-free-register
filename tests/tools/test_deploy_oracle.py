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

    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(deploy_oracle, "_systemctl", fake_systemctl)
    monkeypatch.setattr(
        deploy_oracle,
        "_service_state",
        lambda: {"MainPID": "123", "Result": "success", "ExecMainStatus": "0"},
    )
    monkeypatch.setattr(deploy_oracle, "_require_idle", lambda source: {})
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
            return ""
        raise AssertionError(f"未覆盖的 Git 调用: {args}")

    running = {deploy_oracle.WEB_SERVICE_NAME: True, deploy_oracle.WORKER_SERVICE_NAME: True}

    def fake_systemctl(*args: str, **_kwargs) -> str:
        systemd_calls.append(args)
        if args[0] == "stop":
            running[args[1]] = False
            return ""
        if args[0] == "start":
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

    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(deploy_oracle, "_detect_topology", lambda: "split")
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(deploy_oracle, "_systemctl", fake_systemctl)
    monkeypatch.setattr(deploy_oracle, "_service_state", fake_state)
    monkeypatch.setattr(deploy_oracle, "_pid_exists", lambda _pid: False)
    monkeypatch.setattr(deploy_oracle, "_port_is_open", lambda: False)
    monkeypatch.setattr(deploy_oracle, "_wait_for_idle", lambda _s, _t: {})
    monkeypatch.setattr(deploy_oracle, "_require_idle", lambda _s: {})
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

    monkeypatch.setattr(deploy_oracle, "_git", fake_git)
    monkeypatch.setattr(deploy_oracle, "_detect_topology", lambda: "split")
    monkeypatch.setattr(deploy_oracle, "_backup_receipt", lambda **kwargs: None)
    monkeypatch.setattr(deploy_oracle, "_wait_for_idle", lambda _s, _t: {})
    monkeypatch.setattr(deploy_oracle, "_require_idle", lambda _s: {})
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
