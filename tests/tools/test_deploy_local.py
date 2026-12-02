from __future__ import annotations

import plistlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from tools import deploy_local


def _plist(label: str, role: str, current: Path, interpreter: Path) -> dict:
    arguments = [str(interpreter), str(current / f"{role}.py")]
    if role == "web":
        arguments += ["--port", "8000"]
    arguments += ["--shutdown-timeout", "55"]
    return {
        "Label": label,
        "ProgramArguments": arguments,
        "WorkingDirectory": str(current),
        "EnvironmentVariables": {
            "TURB_RUNTIME_MODE": role,
            "TURB_RUNTIME_DIR": "/private/runtime",
            "TASK_RUN_LOG_ROOT": "/private/task-logs",
            "TURB_BOOTSTRAP_ENV_FILE": "/private/bootstrap.env",
            "WEBUI_AUTH_CODE": "keep-me",
        },
        "StandardOutPath": f"/private/logs/{role}.stdout.log",
        "StandardErrorPath": f"/private/logs/{role}.stderr.log",
        "KeepAlive": {"SuccessfulExit": False},
        "ThrottleInterval": 5,
    }


def test_retarget_plist_only_changes_release_entrypoint_and_optional_interpreter(
    tmp_path: Path,
) -> None:
    current = tmp_path / "current"
    release = tmp_path / "release"
    current.mkdir()
    release.mkdir()
    interpreter = Path("/opt/python/bin/python")
    original = _plist("com.example.web", "web", current, Path("/opt/old/python"))

    updated = deploy_local._retarget_plist(
        original,
        role="web",
        release=release,
        interpreter=interpreter,
    )

    assert updated["WorkingDirectory"] == str(release)
    assert updated["ProgramArguments"][0] == str(interpreter)
    assert updated["ProgramArguments"][1] == str(release / "web.py")
    assert updated["ProgramArguments"][2:] == original["ProgramArguments"][2:]
    assert updated["EnvironmentVariables"] == original["EnvironmentVariables"]
    assert updated["StandardOutPath"] == original["StandardOutPath"]
    assert updated["StandardErrorPath"] == original["StandardErrorPath"]
    assert original["WorkingDirectory"] == str(current)
    assert original["ProgramArguments"][1] == str(current / "web.py")


def test_retarget_plist_applies_explicit_web_threads_and_preserves_worker_arguments(tmp_path):
    web = _plist("com.example.web", "web", tmp_path / "old", Path("/opt/python"))
    web["ProgramArguments"] += ["--http-threads", "4"]
    worker = _plist("com.example.worker", "worker", tmp_path / "old", Path("/opt/python"))
    updated = deploy_local._retarget_plist(
        web, role="web", release=tmp_path / "new", http_threads=16,
    )
    arguments = updated["ProgramArguments"]
    assert arguments[arguments.index("--http-threads") + 1] == "16"
    assert web["ProgramArguments"][-1] == "4"
    assert deploy_local._retarget_plist(
        worker, role="worker", release=tmp_path / "new", http_threads=16,
    )["ProgramArguments"][2:] == worker["ProgramArguments"][2:]


@pytest.mark.parametrize("role", ["web", "worker"])
def test_retarget_plist_pins_explicit_native_artifact_without_mutating_original(tmp_path, role):
    original = _plist("com.example", role, tmp_path / "old", Path("/opt/python"))
    original["EnvironmentVariables"]["SENTINEL_RS_BIN"] = "/old/native"
    binary = tmp_path / "sentinel-rs-v2"
    updated = deploy_local._retarget_plist(
        original, role=role, release=tmp_path / "new", sentinel_binary=binary,
    )
    assert updated["EnvironmentVariables"]["SENTINEL_RS_BIN"] == str(binary)
    assert updated["EnvironmentVariables"]["TURB_SENTINEL_RS_BIN"] == str(binary)
    assert original["EnvironmentVariables"]["SENTINEL_RS_BIN"] == "/old/native"
    assert "TURB_SENTINEL_RS_BIN" not in original["EnvironmentVariables"]


@pytest.mark.parametrize("kind", ["relative", "symlink", "directory", "not_executable"])
def test_native_artifact_preflight_rejects_unsafe_file(tmp_path, kind):
    binary = tmp_path / "native"
    binary.write_bytes(b"fixture")
    binary.chmod(0o700)
    selected = binary
    if kind == "relative":
        selected = Path("relative/native")
    elif kind == "symlink":
        selected = tmp_path / "linked"
        selected.symlink_to(binary)
    elif kind == "directory":
        selected = tmp_path
    elif kind == "not_executable":
        binary.chmod(0o600)
    with pytest.raises(deploy_local.DeployError, match="sentinel_binary_invalid"):
        deploy_local.sentinel_binary_identity(selected)


@pytest.mark.parametrize("with_sentinel", [False, True])
def test_deploy_local_stops_and_starts_in_role_order_and_writes_sanitized_receipt(
    tmp_path: Path, with_sentinel: bool,
) -> None:
    source = tmp_path / "source"
    release = tmp_path / "release"
    plist_dir = tmp_path / "LaunchAgents"
    receipt_dir = tmp_path / "receipts"
    source.mkdir()
    release.mkdir()
    plist_dir.mkdir()
    (source / "web.py").write_text("# web\n")
    (source / "worker.py").write_text("# worker\n")
    (release / "web.py").write_text("# web\n")
    (release / "worker.py").write_text("# worker\n")
    binary = tmp_path / "sentinel-rs-v2"
    binary.write_bytes(b"fixture native artifact")
    binary.chmod(0o700)
    interpreter = Path("/opt/python/bin/python")
    for role in ("web", "worker"):
        label = deploy_local.LABELS[role]
        (plist_dir / f"{label}.plist").write_bytes(
            plistlib.dumps(_plist(label, role, source, interpreter))
        )

    calls: list[tuple[str, str]] = []
    loaded = {"web": True, "worker": True}

    def fake_command(arguments, **_kwargs):
        if arguments[0] == "lsof":
            return SimpleNamespace(returncode=1, stdout="")
        action = arguments[1] if arguments[:1] == ["launchctl"] else ""
        role = "web" if "web" in " ".join(arguments) else "worker"
        calls.append((action, role))
        if action == "bootout":
            loaded[role] = False
        elif action == "bootstrap":
            loaded[role] = True
        if action == "print" and not loaded[role]:
            return SimpleNamespace(returncode=1, stdout="")
        pid = 101 if role == "web" else 202
        return SimpleNamespace(returncode=0, stdout=f"pid = {pid}\n")

    def fake_inspect(pid):
        role = "web" if pid == 101 else "worker"
        if not loaded[role]:
            return None
        working = plistlib.loads(
            (plist_dir / f"{deploy_local.LABELS[role]}.plist").read_bytes()
        )["WorkingDirectory"]
        return SimpleNamespace(pid=pid, cwd=working, command=f"{role}.py")

    def fake_identity(role, _config):
        config = plistlib.loads(
            (plist_dir / f"{deploy_local.LABELS[role]}.plist").read_bytes()
        )
        return {
            "role": role,
            "pid": 101 if role == "web" else 202,
            "cwd": config["WorkingDirectory"],
            "release": "newsha123" if Path(config["WorkingDirectory"]) == release else "oldsha123",
        }

    with (
        patch.object(deploy_local, "MANAGER_DIR", plist_dir),
        patch.object(
            deploy_local,
            "_check_release",
            side_effect=[
                {"source_commit": "newsha123"},
                {"source_commit": "oldsha123"},
            ],
        ),
        patch.object(deploy_local, "_inspect_process", side_effect=fake_inspect),
        patch.object(deploy_local, "_run_command", side_effect=fake_command),
        patch.object(deploy_local, "_readiness", return_value=True),
        patch.object(deploy_local, "_idle_snapshot", return_value={"idle": True}),
        patch.object(deploy_local, "_migrate_target", create=True,
                     side_effect=lambda target, configs, timeout: calls.append(("migrate", str(target))) or {"v6": "verified"}),
        patch.object(deploy_local, "_current_identity", side_effect=fake_identity),
    ):
        result = deploy_local.deploy_local(
            source=source,
            release=release,
            receipt_dir=receipt_dir,
            interpreter=interpreter,
            timeout=10,
            **({"sentinel_binary": binary} if with_sentinel else {}),
        )

    assert result["ok"] is True
    assert result["release"] == "newsha123"
    assert set(result) == ({"ok", "release", "status", "pids", "http", "engine_receipt"}
                           | ({"sentinel_binary"} if with_sentinel else set()))
    assert result["http"] == {"ok": True, "paths": []}
    assert [role for action, role in calls if action == "bootout"] == ["web", "worker"]
    assert [role for action, role in calls if action == "bootstrap"] == ["worker", "web"]
    receipt = Path(result["engine_receipt"])
    assert calls.index(("bootout", "worker")) < calls.index(("migrate", str(release))) < calls.index(("bootstrap", "worker"))
    assert receipt.is_file()
    payload = receipt.read_text()
    assert "WEBUI_AUTH_CODE" not in payload
    assert "keep-me" not in payload
    if with_sentinel:
        import hashlib
        expected = {"path": str(binary), "sha256": hashlib.sha256(binary.read_bytes()).hexdigest()}
        assert result["sentinel_binary"] == expected
        import json
        assert json.loads(payload)["sentinel_binary"] == expected
        for role in deploy_local.ROLES:
            env = plistlib.loads(
                (plist_dir / f"{deploy_local.LABELS[role]}.plist").read_bytes(),
            )["EnvironmentVariables"]
            assert env["SENTINEL_RS_BIN"] == str(binary)
            assert env["TURB_SENTINEL_RS_BIN"] == str(binary)


@pytest.mark.parametrize("with_sentinel", [False, True])
def test_deploy_local_restores_original_plists_when_bootstrap_fails(tmp_path: Path, with_sentinel: bool) -> None:
    source = tmp_path / "source"
    release = tmp_path / "release"
    plist_dir = tmp_path / "LaunchAgents"
    receipt_dir = tmp_path / "receipts"
    source.mkdir()
    release.mkdir()
    plist_dir.mkdir()
    (source / "web.py").write_text("# web\n")
    (source / "worker.py").write_text("# worker\n")
    (release / "web.py").write_text("# web\n")
    (release / "worker.py").write_text("# worker\n")
    binary = tmp_path / "sentinel-rs-v2"
    binary.write_bytes(b"fixture native artifact")
    binary.chmod(0o700)
    originals = {}
    for role in ("web", "worker"):
        label = deploy_local.LABELS[role]
        path = plist_dir / f"{label}.plist"
        originals[role] = plistlib.dumps(_plist(label, role, source, Path("/opt/python/bin/python")))
        path.write_bytes(originals[role])

    command_calls: list[tuple[str, str]] = []

    def failing_command(arguments, **_kwargs):
        action = arguments[1]
        role = "web" if "web" in " ".join(arguments) else "worker"
        command_calls.append((action, role))
        if action == "bootstrap" and role == "web":
            return SimpleNamespace(returncode=1, stdout="", stderr="failed")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    loaded = {"web": True, "worker": True}

    def fake_command_with_state(arguments, **_kwargs):
        if arguments[0] == "lsof":
            return SimpleNamespace(returncode=1, stdout="")
        action = arguments[1]
        role = "web" if "web" in " ".join(arguments) else "worker"
        command_calls.append((action, role))
        if action == "bootout":
            loaded[role] = False
        elif action == "bootstrap" and not (role == "web" and loaded.get("worker") is False):
            loaded[role] = True
        if action == "print" and not loaded[role]:
            return SimpleNamespace(returncode=1, stdout="")
        if action == "bootstrap" and role == "web":
            return SimpleNamespace(returncode=1, stdout="", stderr="failed")
        pid = 101 if role == "web" else 202
        return SimpleNamespace(returncode=0, stdout=f"pid = {pid}\n", stderr="")

    with (
        patch.object(deploy_local, "MANAGER_DIR", plist_dir),
        patch.object(
            deploy_local,
            "_check_release",
            side_effect=[
                {"source_commit": "newsha123"},
                {"source_commit": "oldsha123"},
            ],
        ),
        patch.object(deploy_local, "_run_command", side_effect=fake_command_with_state),
        patch.object(deploy_local, "_inspect_process", return_value=None),
        patch.object(deploy_local, "_idle_snapshot", return_value={"idle": True}),
        patch.object(deploy_local, "_readiness", return_value=True),
        patch.object(
            deploy_local,
            "_current_identity",
            side_effect=lambda role, _config: {
                "role": role,
                "pid": 101 if role == "web" else 202,
                "cwd": str(source),
                "release": "oldsha123",
            },
        ),
        patch.object(deploy_local, "_identity_matches", return_value=True),
    ):
        with pytest.raises(deploy_local.DeployError, match="bootstrap_failed"):
            deploy_local.deploy_local(
                source=source,
                release=release,
                receipt_dir=receipt_dir,
                timeout=10,
                **({"sentinel_binary": binary} if with_sentinel else {}),
            )

    for role in ("web", "worker"):
        path = plist_dir / f"{deploy_local.LABELS[role]}.plist"
        assert path.read_bytes() == originals[role]
    assert ("bootstrap", "worker") in command_calls
    assert ("bootstrap", "web") in command_calls
    receipts = list(receipt_dir.glob("deploy-*.json"))
    assert len(receipts) == 1
    assert '"error_code": "bootstrap_failed"' in receipts[0].read_text()
    if with_sentinel:
        assert '"sentinel_binary"' in receipts[0].read_text()


@pytest.mark.parametrize("change", ["binary", "plist"])
def test_pre_stop_recheck_rejects_artifact_or_plist_changed_while_waiting_idle(tmp_path, monkeypatch, change):
    source, release, plist_dir = (tmp_path / name for name in ("source", "release", "LaunchAgents"))
    source.mkdir()
    release.mkdir()
    plist_dir.mkdir()
    for name in ("web.py", "worker.py"):
        (source / name).write_text("# source")
    for role in deploy_local.ROLES:
        label = deploy_local.LABELS[role]
        (plist_dir / f"{label}.plist").write_bytes(plistlib.dumps(
            _plist(label, role, source, Path("/opt/python")),
        ))
    binary = tmp_path / "native"
    binary.write_bytes(b"original")
    binary.chmod(0o700)
    monkeypatch.setattr(deploy_local, "MANAGER_DIR", plist_dir)
    monkeypatch.setattr(deploy_local, "_check_release", lambda path, **kw: {
        "source_commit": "newsha" if path == release else "oldsha",
    })
    monkeypatch.setattr(deploy_local, "_current_identity", lambda *args: {})
    monkeypatch.setattr(deploy_local, "_identity_matches", lambda *args, **kw: True)
    task = deploy_local._Deployment(
        source=source, release=release, receipt_dir=tmp_path / "receipts",
        timeout=10, interpreter=None, allow_same_release=False, sentinel_binary=binary,
    )
    stopped = []
    monkeypatch.setattr(task, "_bootout", lambda role: stopped.append(role))
    def mutate():
        if change == "binary":
            binary.write_bytes(b"replacement")
        else:
            deploy_local._manager_path("web").write_bytes(b"replacement plist")
    monkeypatch.setattr(task, "_wait_idle", mutate)
    with pytest.raises(deploy_local.DeployError, match=(
        "sentinel_binary_changed_concurrently" if change == "binary" else "manager_changed_concurrently"
    )):
        task.run()
    assert stopped == []


@pytest.mark.parametrize("change", ["binary", "plist"])
def test_preview_hash_mismatch_rejects_before_service_stop(tmp_path, monkeypatch, change):
    source, release, plist_dir = (tmp_path / name for name in ("source", "release", "LaunchAgents"))
    source.mkdir()
    release.mkdir()
    plist_dir.mkdir()
    for name in ("web.py", "worker.py"):
        (source / name).write_text("# source")
    for role in deploy_local.ROLES:
        label = deploy_local.LABELS[role]
        (plist_dir / f"{label}.plist").write_bytes(plistlib.dumps(
            _plist(label, role, source, Path("/opt/python")),
        ))
    binary = tmp_path / "native"
    binary.write_bytes(b"original")
    binary.chmod(0o700)
    monkeypatch.setattr(deploy_local, "MANAGER_DIR", plist_dir)
    monkeypatch.setattr(deploy_local, "_check_release", lambda path, **kw: {"source_commit": "newsha"})
    expected = deploy_local.sentinel_binary_identity(binary)
    managers = deploy_local.manager_hashes()
    if change == "binary":
        binary.write_bytes(b"replacement")
    else:
        path = deploy_local._manager_path("web")
        config = plistlib.loads(path.read_bytes())
        config["EnvironmentVariables"]["SENTINEL_RS_BIN"] = "/changed/native"
        path.write_bytes(plistlib.dumps(config))
    stopped = []
    monkeypatch.setattr(deploy_local._Deployment, "_bootout", lambda self, role: stopped.append(role))
    with pytest.raises(deploy_local.DeployError, match=(
        "sentinel_binary_changed_during_preview" if change == "binary" else "manager_changed_during_preview"
    )):
        deploy_local.deploy_local(
            source=source, release=release, receipt_dir=tmp_path / "receipts",
            sentinel_binary=binary, expected_sentinel_sha256=expected["sha256"],
            expected_manager_sha256=managers,
        )
    assert stopped == []


def test_rollback_wait_rejects_false_readiness_payload() -> None:
    task = object.__new__(deploy_local._Deployment)
    task.deadline = 1.0
    task.configs = {"web": {}}
    task.old_release = Path("/old")
    task.previous = "oldsha123"
    with (
        patch.object(deploy_local.time, "monotonic", side_effect=[0.0, 0.0, 0.0, 1.0]),
        patch.object(deploy_local.time, "sleep"),
        patch.object(deploy_local, "_readiness", return_value={"ok": False}),
    ):
        assert task._wait_recovery_ready("web") is False


def test_role_environment_resolves_bootstrap_interpolation_from_manager(tmp_path, monkeypatch):
    bootstrap = tmp_path / "config.env"
    bootstrap.write_text('DATABASE_URL=postgresql://${FIXTURE_DB_HOST}/test\n')
    configs = {"web": {"WorkingDirectory": str(tmp_path), "ProgramArguments": ["/bin/python"],
                       "EnvironmentVariables": {"TURB_BOOTSTRAP_ENV_FILE": str(bootstrap), "TURB_DB_SCHEMA": "test_web"}}}
    def getenv(args, **kwargs):
        values = {"FIXTURE_DB_HOST": "fixture.invalid", "TURB_DB_SCHEMA": "test_manager"}
        return SimpleNamespace(returncode=0 if args[-1] in values else 1, stdout=values.get(args[-1], "") + "\n")
    monkeypatch.setattr(deploy_local, "_run_command", getenv)
    env = deploy_local._role_executions(configs)["web"][1]
    assert env["FIXTURE_DB_HOST"] == "fixture.invalid" and env["TURB_DB_SCHEMA"] == "test_web"


@pytest.mark.parametrize("worker_ok", [True, False])
def test_migration_failure_waits_for_recovered_worker_before_web(tmp_path, monkeypatch, worker_ok):
    cls = deploy_local._Deployment
    for name in ("_load", "_backup_configs", "_wait_idle", "_verify_originals"):
        monkeypatch.setattr(cls, name, lambda self: None)
    configs = {role: {"ProgramArguments": ["/bin/python", role + ".py", "--port", "8888"]}
               for role in deploy_local.ROLES}
    def load(self):
        self.configs = self.next = configs
        self.original = {role: plistlib.dumps(config) for role, config in configs.items()}
    monkeypatch.setattr(cls, "_load", load)
    monkeypatch.setattr(cls, "_bootout", lambda self, role: self.touched.append(role))
    monkeypatch.setattr(cls, "_check_logs", lambda self, role: None)
    monkeypatch.setattr(deploy_local, "_listener_pids", lambda port: set())
    monkeypatch.setattr(deploy_local, "_loaded_pid", lambda role: None)
    monkeypatch.setattr(deploy_local, "_manager_path", lambda role: tmp_path / role)
    monkeypatch.setattr(deploy_local, "_migrate_target",
                        lambda *args: (_ for _ in ()).throw(deploy_local.DeployError("diagnostic_migration_v5_apply_failed")))
    trace = []
    def command(args, **kwargs):
        trace.append(("bootstrap", Path(args[-1]).name))
        return SimpleNamespace(returncode=0)
    def ready(self, role):
        trace.append(("ready", role))
        return role != "worker" or worker_ok
    monkeypatch.setattr(deploy_local, "_run_command", command)
    monkeypatch.setattr(cls, "_wait_recovery_ready", ready)
    with pytest.raises(deploy_local.DeployError, match="diagnostic_migration_v5_apply_failed"):
        deploy_local.deploy_local(source=tmp_path, release=tmp_path, receipt_dir=tmp_path / "receipts")
    assert trace == [("bootstrap", "worker"), ("ready", "worker")] + ([("bootstrap", "web"), ("ready", "web")] if worker_ok else [])
