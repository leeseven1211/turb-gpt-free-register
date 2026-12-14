"""角色身份与排空核验；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from tools import deploy_local as api


def _current_identity(role: str, config: dict[str, Any]) -> dict[str, Any]:
    environment = config.get("EnvironmentVariables")
    if not isinstance(environment, dict) or not environment.get("TURB_RUNTIME_DIR"):
        api._fail("runtime_directory_missing")
    path = api.Path(str(environment["TURB_RUNTIME_DIR"])) / f"{role}.json"
    try:
        value = api.json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise api.DeployLocalError("identity_unavailable") from exc
    if not isinstance(value, dict):
        api._fail("identity_invalid")
    return value


def _loaded_pid(role: str) -> int | None:
    result = api._run_command(["launchctl", "print", f"{api.DOMAIN}/{api.LABELS[role]}"])
    if result.returncode:
        return None
    match = api.re.search(r"(?m)^\s*pid = ([1-9][0-9]*)\s*$", result.stdout)
    return int(match.group(1)) if match else 0


def _identity_matches(
    role: str,
    identity: dict[str, Any],
    *,
    release: str,
    cwd: Path,
) -> bool:
    pid = identity.get("pid")
    if (
        identity.get("role") not in (None, role)
        or identity.get("release") != release
        or identity.get("cwd") != str(cwd)
        or type(pid) is not int
        or api._loaded_pid(role) != pid
    ):
        return False
    observed = api._inspect_process(pid)
    if observed is None:
        return False
    return all(
        identity.get(key) == getattr(observed, key)
        for key in ("pid", "process_start", "cwd", "command")
        if identity.get(key) is not None
    )


def _port(config: dict[str, Any]) -> int:
    arguments = config.get("ProgramArguments", [])
    try:
        return int(arguments[arguments.index("--port") + 1])
    except (ValueError, IndexError, TypeError):
        api._fail("web_port_missing")
    raise AssertionError


def _listener_pids(port: int) -> set[int]:
    result = api._run_command(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"])
    if result.returncode not in (0, 1):
        api._fail("listener_probe_failed")
    return {int(item) for item in result.stdout.split() if item.isdigit()}


def _launchd_environment(configs: dict) -> dict:
    """读取 GUI manager 对数据库与 bootstrap 的覆盖，不继承部署 shell 的凭据。"""
    import pwd

    user = pwd.getpwuid(api.os.getuid())
    environment = {"HOME": user.pw_dir, "USER": user.pw_name, "LOGNAME": user.pw_name}
    keys = ("HOME", "USER", "LOGNAME", "PATH", "DATABASE_URL", "TURB_DB_SCHEMA",
            "OPERATION_TASK_DB_SCHEMA", "TURB_BOOTSTRAP_ENV_FILE", "TURB_INSTANCE_ID",
            "TURB_ALLOW_PRODUCTION_DB", "TURB_CONFIG_ENCRYPTION_KEY", "PYTHON_DOTENV_DISABLED",
            "PGHOST", "PGHOSTADDR", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD", "PGPASSFILE",
            "PGSERVICE", "PGSERVICEFILE", "PGOPTIONS", "PGSSLMODE")
    def read_key(key):
        result = api._run_command(["launchctl", "getenv", key], timeout=5)
        if result.returncode not in (0, 1):
            api._fail("manager_environment_invalid")
        if result.returncode == 0 and result.stdout:
            environment[key] = result.stdout.removesuffix("\n")

    for key in keys:
        read_key(key)
    referenced = set()
    for config in configs.values():
        path = (config["EnvironmentVariables"].get("TURB_BOOTSTRAP_ENV_FILE")
                or environment.get("TURB_BOOTSTRAP_ENV_FILE") or api.Path(config["WorkingDirectory"]) / ".env")
        if api.Path(path).is_file():
            referenced.update(api.re.findall(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?=\}|:-)", api.Path(path).read_text()))
    for key in sorted(referenced.difference(keys)):
        read_key(key)
    return environment


def _role_executions(configs: dict) -> dict:
    base = api._launchd_environment(configs)
    return {role: (config["ProgramArguments"][0], {**base, **config["EnvironmentVariables"]})
            for role, config in configs.items()}


def _idle_snapshot(configs: dict[str, dict[str, Any]], identities: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """用现役角色环境读取既有排空计数，先核对两角色实际存储域。"""
    from tools.deploy_diagnostics import MigrationError, local_idle_facts

    try:
        facts = local_idle_facts(api.Path(configs["worker"]["WorkingDirectory"]), api._role_executions(configs))
    except MigrationError as exc:
        raise api.DeployLocalError(str(exc)) from None
    worker = facts.get("worker")
    if not worker:
        api._fail("worker_record_missing")
    counts = facts.get("counts")
    permits, leases = facts.get("permits"), facts.get("leases")
    if not isinstance(counts, dict) or not api.REQUIRED_COUNTS <= counts.keys():
        api._fail("idle_counts_invalid")
    if any(type(value) is not int or value < 0 for value in counts.values()):
        api._fail("idle_counts_invalid")
    worker_ok = (
        worker["pid"] == identities["worker"].get("pid")
        and worker["release"] == identities["worker"].get("release")
        and 0 <= float(worker["age"]) < 20
    )
    return {
        "idle": bool(worker_ok and all(value == 0 for value in counts.values())
                    and permits == 0 and leases == 0),
        "counts": counts,
        "permits": permits,
        "leases": leases,
    }


def _readiness(role: str, config: dict[str, Any], release: Path, sha: str) -> bool:
    identity = api._current_identity(role, config)
    if not api._identity_matches(role, identity, release=sha, cwd=release):
        return False
    if role == "worker":
        environment = {
            "PATH": api.os.defpath, "HOME": str(api.Path.home()), "PYTHONDONTWRITEBYTECODE": "1",
            **config["EnvironmentVariables"],
        }
        result = api._run_command([
            config["ProgramArguments"][0], str(release / "tools/check_runtime.py"),
            "--instance-id", str(environment["TURB_INSTANCE_ID"]),
            "--release", sha, "--pid", str(identity["pid"]),
            "--process-start", str(identity.get("owner_process_start", "")),
            "--runtime-dir", str(environment["TURB_RUNTIME_DIR"]),
        ], timeout=12, env=environment, cwd=release)
        return result.returncode == 0 and '"ok": true' in result.stdout.lower()
    port = api._port(config)
    if api._listener_pids(port) != {identity["pid"]}:
        return {"ok": False, "paths": []}
    from tools.check_startup import check_startup

    probes = check_startup(f"http://127.0.0.1:{port}", timeout=4)
    paths = [probe.path for probe in probes if probe.ok]
    if not all(probe.ok for probe in probes):
        return {"ok": False, "paths": paths}
    try:
        with api.urllib.request.urlopen(f"http://127.0.0.1:{port}/login", timeout=4) as response:
            if response.status != 200:
                return {"ok": False, "paths": paths}
    except (OSError, api.urllib.error.URLError):
        return {"ok": False, "paths": paths}
    paths.append("/login")
    return {"ok": True, "paths": paths}


def _migrate_target(release: Path, configs: dict, timeout: float) -> dict:
    from tools.deploy_diagnostics import MigrationError, migrate_release

    # 旧版发布包没有诊断迁移，新版缺少门禁属于不完整交付。
    if not (release / "tools/deploy_diagnostics.py").is_file():
        if any((release / "tools/migrations").glob("migrate_operation_diagnostic*.py")):
            api._fail("diagnostic_migration_helper_missing")
        return {}
    roles = api._role_executions(configs)
    try:
        return migrate_release(release, roles, timeout=timeout)
    except MigrationError as exc:
        raise api.DeployLocalError(str(exc)) from None
