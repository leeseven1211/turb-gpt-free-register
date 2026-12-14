"""切换状态与失败恢复；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from tools import deploy_local as api


class _Deployment:
    def __init__(
        self,
        *,
        source: Path,
        release: Path,
        receipt_dir: Path,
        timeout: float,
        interpreter: Path | None,
        allow_same_release: bool,
        http_threads: int | None = None,
        sentinel_binary: Path | None = None,
        expected_sentinel_sha256: str | None = None,
        expected_manager_sha256: dict[str, str] | None = None,
    ) -> None:
        self.source = source.resolve()
        self.release = release.resolve()
        self.receipt_dir = receipt_dir
        self.timeout = timeout
        self.deadline = api.time.monotonic() + timeout
        self.interpreter = interpreter
        self.allow_same_release = allow_same_release
        self.http_threads = http_threads
        self.sentinel_binary = sentinel_binary
        self.expected_sentinel_sha256 = expected_sentinel_sha256
        self.expected_manager_sha256 = expected_manager_sha256
        self.sentinel_identity: dict[str, str] | None = None
        self.configs: dict[str, dict[str, Any]] = {}
        self.original: dict[str, bytes] = {}
        self.next: dict[str, dict[str, Any]] = {}
        self.identities: dict[str, dict[str, Any]] = {}
        self.touched: list[str] = []
        self.bootstrapped: list[str] = []
        self.log_offsets: dict[str, dict[str, int]] = {}
        self.target = ""
        self.previous = ""
        self.old_release = api.Path()
        self.receipt: api.Path | None = None

    def _budget(self, maximum: float) -> float:
        remaining = self.deadline - api.time.monotonic()
        if remaining <= 0:
            api._fail("timeout")
        return min(maximum, remaining)

    def _load(self) -> None:
        if not self.source.is_dir() or not (self.source / "web.py").is_file() or not (self.source / "worker.py").is_file():
            api._fail("source_invalid")
        if self.release.is_symlink() or not self.release.is_dir():
            api._fail("release_invalid")
        report = api._check_release(self.release, validate_project=True)
        self.target = str(report["source_commit"])
        if self.sentinel_binary is not None:
            self.sentinel_identity = api.sentinel_binary_identity(self.sentinel_binary)
            if (self.expected_sentinel_sha256 is not None
                    and self.sentinel_identity["sha256"] != self.expected_sentinel_sha256):
                api._fail("sentinel_binary_changed_during_preview")
        for role in api.ROLES:
            path = api._manager_path(role)
            if path.is_symlink() or not path.is_file():
                api._fail("manager_file_invalid")
            payload = path.read_bytes()
            if (self.expected_manager_sha256 is not None
                    and api.hashlib.sha256(payload).hexdigest() != self.expected_manager_sha256.get(role)):
                api._fail("manager_changed_during_preview")
            try:
                config = api.plistlib.loads(payload)
            except (OSError, api.plistlib.InvalidFileException, ValueError) as exc:
                raise api.DeployLocalError("manager_plist_invalid") from exc
            if config.get("Label") != api.LABELS[role]:
                api._fail("manager_label_invalid")
            self.original[role] = payload
            self.configs[role] = config
            self.next[role] = api._retarget_plist(
                config, role=role, release=self.release, interpreter=self.interpreter,
                http_threads=self.http_threads,
                sentinel_binary=self.sentinel_binary,
            )
            environment = config.get("EnvironmentVariables", {})
            for key in ("StandardOutPath", "StandardErrorPath"):
                value = config.get(key)
                self.log_offsets.setdefault(role, {})[key] = (
                    api.Path(value).stat().st_size if isinstance(value, str) and api.Path(value).is_file() else 0
                )
        old_paths = {api.Path(self.configs[role]["WorkingDirectory"]).resolve() for role in api.ROLES}
        if len(old_paths) != 1:
            api._fail("old_release_mismatch")
        old_release = next(iter(old_paths))
        self.old_release = old_release
        old_report = api._check_release(old_release, validate_project=True)
        self.previous = str(old_report["source_commit"])
        if self.previous == self.target and not self.allow_same_release:
            api._fail("target_already_deployed")
        for role in api.ROLES:
            identity = api._current_identity(role, self.configs[role])
            if not api._identity_matches(role, identity, release=self.previous, cwd=old_release):
                api._fail("identity_mismatch")
            self.identities[role] = identity

    def _write_receipt(self, payload: dict[str, Any]) -> Path:
        self.receipt_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = self.receipt_dir / f"deploy-{api.datetime.now().strftime('%Y%m%d-%H%M%S')}-{api.uuid.uuid4().hex[:8]}.json"
        api._atomic_write(path, (api.json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode())
        self.receipt = path
        return path

    def _backup_configs(self) -> None:
        self.receipt_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        for role in api.ROLES:
            api._atomic_write(self.receipt_dir / f"{role}.original.plist", self.original[role])

    def _wait_stopped(self, role: str) -> None:
        while api.time.monotonic() < self.deadline:
            identity = self.identities.get(role)
            process_gone = identity is None or api._inspect_process(identity.get("pid")) is None
            if api._loaded_pid(role) is None and process_gone:
                return
            api.time.sleep(min(0.2, self._budget(0.2)))
        api._fail("stop_timeout")

    def _wait_identity_stopped(self, role: str, identity: dict[str, Any] | None) -> bool:
        pid = identity.get("pid") if identity else None
        while api.time.monotonic() < self.deadline:
            loaded = api._loaded_pid(role)
            process_gone = pid is None or api._inspect_process(pid) is None
            if loaded is None and process_gone:
                return True
            api.time.sleep(min(0.2, self._budget(0.2)))
        return False

    def _wait_idle(self) -> None:
        while api.time.monotonic() < self.deadline:
            if api._idle_snapshot(self.configs, self.identities).get("idle") is True:
                return
            api.time.sleep(min(1.0, self._budget(1.0)))
        api._fail("idle_timeout")

    def _bootout(self, role: str) -> None:
        if role not in self.touched:
            self.touched.append(role)
        result = api._run_command(
            ["launchctl", "bootout", f"{api.DOMAIN}/{api.LABELS[role]}"],
            timeout=self._budget(65),
        )
        if result.returncode:
            api._fail("bootout_failed")
        self._wait_stopped(role)

    def _bootstrap(self, role: str) -> None:
        if role not in self.bootstrapped:
            self.bootstrapped.append(role)
        result = api._run_command(
            ["launchctl", "bootstrap", api.DOMAIN, str(api._manager_path(role))],
            timeout=self._budget(20),
        )
        if result.returncode:
            api._fail("bootstrap_failed")

    def _check_logs(self, role: str) -> None:
        for key, offset in self.log_offsets[role].items():
            value = self.configs[role].get(key)
            if not isinstance(value, str):
                continue
            path = api.Path(value)
            if not path.is_file():
                continue
            with path.open("rb") as stream:
                stream.seek(offset if path.stat().st_size >= offset else 0)
                tail = stream.read().decode(errors="replace")
            if any(flag in tail for flag in api.STOP_FLAGS):
                api._fail("service_drain_incomplete")

    def _wait_ready(self, role: str):
        while api.time.monotonic() < self.deadline:
            result = api._readiness(role, self.next[role], self.release, self.target)
            if result is True or isinstance(result, dict) and result.get("ok") is True:
                return {"ok": True, "paths": []} if role == "web" and result is True else result
            api.time.sleep(min(0.5, self._budget(0.5)))
        api._fail(f"{role}_ready_timeout")

    @staticmethod
    def _ready_result(result: Any) -> bool:
        return result is True or isinstance(result, dict) and result.get("ok") is True

    def _wait_recovery_ready(self, role: str) -> bool:
        deadline = min(self.deadline, api.time.monotonic() + 30)
        while api.time.monotonic() < deadline:
            try:
                if self._ready_result(
                    api._readiness(role, self.configs[role], self.old_release, self.previous)
                ):
                    return True
            except BaseException:
                pass
            api.time.sleep(min(0.5, max(0.0, deadline - api.time.monotonic())))
        return False

    def _rollback(self) -> dict[str, Any]:
        errors = []
        for role in reversed(self.bootstrapped):
            loaded_pid = api._loaded_pid(role)
            try:
                identity = api._current_identity(role, self.next[role])
            except BaseException:
                identity = {"pid": loaded_pid} if loaded_pid is not None else None
            try:
                result = api._run_command(
                    ["launchctl", "bootout", f"{api.DOMAIN}/{api.LABELS[role]}"], timeout=10,
                )
                if result.returncode:
                    errors.append(f"{role}_bootout")
                if not self._wait_identity_stopped(role, identity):
                    errors.append(f"{role}_stop")
            except BaseException:
                errors.append(f"{role}_bootout")
        for role in api.ROLES:
            if role in self.touched or role in self.bootstrapped:
                try:
                    api._atomic_write(api._manager_path(role), self.original[role])
                except BaseException:
                    errors.append(f"{role}_plist")
        for role in ("worker", "web"):
            if f"{role}_plist" in errors:
                break
            if api._loaded_pid(role) is None:
                try:
                    result = api._run_command(
                        ["launchctl", "bootstrap", api.DOMAIN, str(api._manager_path(role))], timeout=20,
                    )
                    if result.returncode:
                        errors.append(f"{role}_bootstrap")
                        break
                except BaseException:
                    errors.append(f"{role}_bootstrap")
                    break
            if not self._wait_recovery_ready(role):
                errors.append(f"{role}_readiness")
                break
        return {"ok": not errors, "errors": errors}

    def _verify_originals(self) -> None:
        for role in api.ROLES:
            path = api._manager_path(role)
            if path.is_symlink() or not path.is_file() or path.read_bytes() != self.original[role]:
                api._fail("manager_changed_concurrently")
        if self.sentinel_identity is not None:
            if api.sentinel_binary_identity(self.sentinel_binary) != self.sentinel_identity:
                api._fail("sentinel_binary_changed_concurrently")

    def run(self) -> dict[str, Any]:
        self._load()
        self._backup_configs()
        self._wait_idle()
        self._verify_originals()
        for role in api.ROLES:
            self._bootout(role)
            self._check_logs(role)
            if role == "web":
                self._wait_idle()
        self._verify_originals()
        if api._listener_pids(api._port(self.configs["web"])):
            api._fail("port_not_closed")
        migration_started = api.time.monotonic()
        migrations = api._migrate_target(self.release, self.next, self.timeout)
        self.deadline += api.time.monotonic() - migration_started
        for role in api.ROLES:
            api._atomic_write(api._manager_path(role), api.plistlib.dumps(self.next[role], sort_keys=False))
        self._bootstrap("worker")
        self._wait_ready("worker")
        self._bootstrap("web")
        http = self._wait_ready("web")
        pids = {
            role: api._current_identity(role, self.next[role]).get("pid")
            for role in api.ROLES
        }
        receipt = self._write_receipt({
            "ok": True, "status": "deployed", "release": self.target,
            "previous_release": self.previous, "pids": pids, "http": http,
            **({"diagnostic_migrations": migrations} if migrations else {}),
            **({"sentinel_binary": self.sentinel_identity} if self.sentinel_identity else {}),
        })
        return {
            "ok": True, "release": self.target, "status": "deployed",
            "pids": pids, "http": http, "engine_receipt": str(receipt),
            **({"sentinel_binary": self.sentinel_identity} if self.sentinel_identity else {}),
        }
