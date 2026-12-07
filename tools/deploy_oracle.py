"""Oracle 现有 combined 服务的受控代码切换引擎。"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import runpy
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

_PROC = Path("/proc")
SERVICE_NAME = "turb-gpt-free-register.service"
WEB_SERVICE_NAME = "turb-oracle-web.service"
WORKER_SERVICE_NAME = "turb-oracle-worker.service"
SPLIT_SERVICES = {"web": WEB_SERVICE_NAME, "worker": WORKER_SERVICE_NAME}
SERVICE_PORT = 8000
_NON_RUNTIME_PREFIXES = ("docs/", "tests/", ".github/", ".codex/", "frontend/")
_DEPLOY_TOOLS = {
    "tools/deploy.py",
    "tools/deploy_local.py",
    "tools/deploy_oracle.py",
    ".gitignore",
    "requirements.in",
    "requirements-dev.txt",
    "requirements-dev.in",
}


class DeployOracleError(RuntimeError):
    """Oracle 部署失败，``code`` 是稳定的机器可读分类。"""

    def __init__(self, message: str, code: str = "deploy_failed") -> None:
        super().__init__(code)
        self.message = message
        self.code = code


DeployError = DeployOracleError


def _git(source: Path, *args: str, timeout: float = 30) -> str:
    result = subprocess.run(
        ["git", "-C", str(source), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[:240]
        raise DeployError(f"Git 操作失败: {' '.join(args)}: {detail}", "git_failed")
    return result.stdout.strip()


def _systemctl(*args: str, timeout: float = 30) -> str:
    prefix = ["sudo", "-n"] if args and args[0] in {"start", "stop", "restart"} else []
    result = subprocess.run(
        [*prefix, "systemctl", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[:240]
        raise DeployError(f"systemd 操作失败: {' '.join(args)}: {detail}", "manager_failed")
    return result.stdout


def _detect_topology() -> str:
    """只读探测 Oracle 当前安装的 systemd 拓扑（split 或 combined）。"""
    loaded: dict[str, bool] = {}
    for role, unit in SPLIT_SERVICES.items():
        try:
            result = subprocess.run(
                ["systemctl", "show", unit, "--property=LoadState", "--value"],
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return "combined"
        if result.returncode:
            return "combined"
        loaded[role] = result.stdout.strip() == "loaded"
    if all(loaded.values()):
        return "split"
    if any(loaded.values()):
        raise DeployOracleError("Oracle 双进程服务安装不完整", "oracle_split_services_incomplete")
    return "combined"


def _service_state(service_name: str = SERVICE_NAME) -> dict[str, str]:
    output = _systemctl(
        "show",
        service_name,
        "--property=MainPID,Result,ExecMainCode,ExecMainStatus,ActiveState,SubState",
    )
    return dict(line.split("=", 1) for line in output.splitlines() if "=" in line)


def _pid_exists(pid: int) -> bool:
    return bool(pid) and Path(f"/proc/{pid}").exists()


def _port_is_open() -> bool:
    with socket.socket() as connection:
        connection.settimeout(0.5)
        return connection.connect_ex(("127.0.0.1", SERVICE_PORT)) == 0


# 预合并时 checkout 可能还没有本版部署工具。子进程从现役版本加载存储护栏，
# 用角色自己的解释器和环境连接；管道只返回域指纹或计数。
_IDLE_PROBE = """
import hashlib, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from config.env_loader import ensure_loaded
from core.storage import postgres
from core.storage.operations.permits import _settlement_domain
from psycopg import sql
ensure_loaded()
domain = _settlement_domain()
if not domain.database_url:
    raise SystemExit(2)
expected = sys.argv[1]
with postgres.connect_dedicated(domain.database_url) as conn:
    row = conn.execute("SELECT current_database(), inet_server_addr()::text, inet_server_port(), "
                       "(SELECT oid FROM pg_database WHERE datname=current_database())").fetchone()
    server = (row[1], row[2]) if row[1] else (conn.info.host, conn.info.port)
    if not row[0] or not all(server):
        raise SystemExit(2)
    identity = hashlib.sha256(json.dumps([domain.domain_id, row[0], row[3], server]).encode()).hexdigest()
    if not expected:
        print(json.dumps(identity))
        raise SystemExit(0)
    if expected != identity:
        raise SystemExit(3)
    states = ["running", "waiting", "stopping", "cancelling", "settling"]
    result = {}
    conn.execute("BEGIN READ ONLY")
    conn.execute("SET LOCAL statement_timeout='15s'")
    if os.environ.get("_TURB_DEPLOY_WORKER_PID"):
        recorded = conn.execute(sql.SQL("SELECT pid, process_start FROM {} WHERE instance_id=%s").format(
            sql.Identifier(domain.permit_schema, "runtime_workers")), (os.getenv("TURB_INSTANCE_ID") or "default",)).fetchone()
        if not recorded or (str(recorded[0]), recorded[1]) != (
            os.environ["_TURB_DEPLOY_WORKER_PID"], os.environ["_TURB_DEPLOY_WORKER_START"]
        ):
            raise SystemExit(4)
    for table in ("registration_jobs", "registration_runs", "operation_tasks", "operation_runs"):
        schema = domain.permit_schema if table.startswith("registration_") else domain.operation_schema
        rows = conn.execute(sql.SQL("SELECT status,count(*) FROM {} WHERE status=ANY(%s) GROUP BY status")
                            .format(sql.Identifier(schema, table)), (states,)).fetchall()
        result[table] = dict(rows)
    for key, schema, table, where in (
        ("permits", domain.permit_schema, "operation_execution_permits", "released_at IS NULL"),
        ("leases", domain.operation_schema, "account_operation_leases", "expires_at>now()"),
        ("resources", domain.operation_schema, "operation_resources", "released_at IS NULL"),
    ):
        result[key] = conn.execute(sql.SQL("SELECT count(*) FROM {} WHERE " + where)
                                   .format(sql.Identifier(schema, table))).fetchone()[0]
    print(json.dumps(result))
"""


def _idle_probe(source, execution, expected=""):
    interpreter, environment = execution
    try:
        completed = subprocess.run(
            [str(interpreter), "-I", "-B", "-c", _IDLE_PROBE, expected],
            cwd=source, env=environment, capture_output=True, timeout=45,
        )
        if completed.returncode == 4:
            raise DeployError("现役 worker 与数据库登记实例不一致", "idle_worker_identity_mismatch")
        if completed.returncode == 3:
            raise DeployError("双角色排空数据库或 schema 不一致", "idle_role_domain_mismatch")
        if completed.returncode:
            raise ValueError
        return json.loads(completed.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise DeployError("读取角色排空存储域失败", "idle_database_probe_failed") from None


def _process_start_ns(process: Path) -> int:
    # /proc/PID/stat 的 comm 可含空格和括号，第 22 个字段是自开机以来的启动 tick。
    fields = (process / "stat").read_text().rsplit(")", 1)[1].split()
    ticks = int(fields[19])
    boot = next(int(line.split()[1]) for line in (_PROC / "stat").read_text().splitlines()
                if line.startswith("btime "))
    return boot * 10**9 + ticks * 10**9 // os.sysconf("SC_CLK_TCK")


_DRAIN_STORAGE_KEYS = frozenset({
    "DATABASE_URL", "TURB_DB_SCHEMA", "OPERATION_TASK_DB_SCHEMA",
    "TURB_INSTANCE_ID", "TURB_ALLOW_PRODUCTION_DB",
})


def _connection_target_fixed(source: Path, interpreter: str, env: dict) -> bool:
    """由现役 libpq parser 核对选库、端点和角色，不读取已变更文件。"""
    program = """
import json, os
from psycopg.conninfo import conninfo_to_dict
params = conninfo_to_dict(os.environ['DATABASE_URL'])
keys = {'host':'PGHOST', 'hostaddr':'PGHOSTADDR', 'port':'PGPORT', 'dbname':'PGDATABASE', 'user':'PGUSER'}
fixed = all(params.get(key) or variable in os.environ for key,variable in keys.items())
# service 中的参数优先于 PG 默认值。只有目标全部显式写在 DSN，或 service
# 本身及其文件选择也已固定，才能排除旧 bootstrap 偷带另一组连接目标。
if not all(params.get(key) for key in keys):
    service = params.get('service') or os.environ.get('PGSERVICE')
    fixed = fixed and (bool(params.get('service')) or 'PGSERVICE' in os.environ)
    if service:
        fixed = fixed and all(key in os.environ for key in ('PGSERVICEFILE', 'PGSYSCONFDIR'))
# 多端点的选择策略也影响实际接入的服务端，不能借用文件中的未知旧默认值。
if any(',' in (params.get(key) or os.environ.get(variable,'')).strip() for key,variable in keys.items()):
    fixed = fixed and all(params.get(key) or variable in os.environ for key,variable in (
        ('target_session_attrs','PGTARGETSESSIONATTRS'), ('load_balance_hosts','PGLOADBALANCEHOSTS')))
print(json.dumps(bool(fixed)))
"""
    result = subprocess.run([interpreter, "-I", "-B", "-c", program], cwd=source, env=env,
                            capture_output=True, timeout=10, check=True)
    return json.loads(result.stdout) is True


def _freeze_drain_environment(source: Path, interpreter: str, env: dict, started: int) -> dict:
    """只补齐能够确认的启动存储值，排空期间不再重读可变 bootstrap。"""
    captured = dict(env)
    disabled = str(env.get("PYTHON_DOTENV_DISABLED", "")).strip().lower() in {"1", "true", "yes", "on", "y"}
    if not disabled:
        bootstrap = Path(env.get("TURB_BOOTSTRAP_ENV_FILE") or source / ".env")
        if not bootstrap.is_absolute():
            raise ValueError
        if bootstrap.exists():
            before = bootstrap.stat()
            if before.st_ctime_ns >= started:
                if not _DRAIN_STORAGE_KEYS <= env.keys() or not _connection_target_fixed(source, interpreter, env):
                    raise ValueError
                captured["PYTHON_DOTENV_DISABLED"] = "1"
                captured.pop("TURB_BOOTSTRAP_ENV_FILE", None)
                return captured
            # 复用现役 loader 的完整启动语义：运行配置激活后只加载 bootstrap
            # 字段，文件中的 PG 默认值并未进入角色环境，不能替它补入。
            program = (
                "import json,os,sys; sys.path.insert(0,'.'); "
                "from config.env_loader import ensure_loaded; ensure_loaded(); "
                "keys=set(json.loads(sys.argv[1])); "
                "print(json.dumps({k:v for k,v in os.environ.items() if k in keys or k.startswith('PG')}))"
            )
            result = subprocess.run(
                [interpreter, "-I", "-B", "-c", program, json.dumps(sorted(_DRAIN_STORAGE_KEYS))],
                cwd=source, env=env, capture_output=True, timeout=10, check=True,
            )
            values = json.loads(result.stdout)
            if not isinstance(values, dict) or any(not isinstance(k, str) or not isinstance(v, str)
                                                  for k, v in values.items()):
                raise ValueError
            after = bootstrap.stat()
            if (before.st_dev, before.st_ino, before.st_size, before.st_ctime_ns) != (
                after.st_dev, after.st_ino, after.st_size, after.st_ctime_ns
            ):
                raise ValueError
            for key in list(captured):
                if key in _DRAIN_STORAGE_KEYS or key.startswith("PG"):
                    captured.pop(key)
            captured.update(values)
        elif env.get("TURB_BOOTSTRAP_ENV_FILE"):
            raise ValueError
    captured["PYTHON_DOTENV_DISABLED"] = "1"
    # env_path() 在禁用 dotenv 前也校验外部路径；快照不再依赖其存续。
    captured.pop("TURB_BOOTSTRAP_ENV_FILE", None)
    return captured


def _running_execution(source: Path, unit: str) -> tuple[str, dict]:
    """排空绑定现役 MainPID 的启动环境，停机后继续使用同一快照。"""
    try:
        properties = _unit_properties(unit)
        pid = int(properties["MainPID"])
        if pid <= 0:
            raise ValueError
        process = _PROC / str(pid)
        if (process / "cwd").resolve(strict=True) != source:
            raise ValueError
        interpreter = os.fsdecode((process / "cmdline").read_bytes().split(b"\0", 1)[0])
        if not Path(interpreter).is_absolute():
            raise ValueError
        env = dict(os.fsdecode(value).split("=", 1)
                   for value in (process / "environ").read_bytes().split(b"\0") if b"=" in value)
        if not env.get("DATABASE_URL"):
            raise ValueError
        kernel_started = _process_start_ns(process)
        identity_keys = ("ExecMainPID", "ExecMainStartTimestamp", "ExecMainStartTimestampMonotonic")
        precise = (
            all(type(properties.get(key)) is int for key in identity_keys)
            and properties["ExecMainPID"] == pid
            and 0 < properties["ExecMainStartTimestamp"] * 1000 <= time.time_ns()
            and 0 < properties["ExecMainStartTimestampMonotonic"] * 1000 <= time.monotonic_ns()
        )
        # systemd 的双时钟属性是机器微秒值；/proc btime 只有整秒精度，
        # 仍保留其启动身份核验与保守回退，不用时间容差放宽文件变更检查。
        started = properties["ExecMainStartTimestamp"] * 1000 if precise else kernel_started
        if unit != WEB_SERVICE_NAME:
            stamp = subprocess.run(["ps", "-p", str(pid), "-o", "lstart="], capture_output=True,
                                   check=True, timeout=5, text=True).stdout.strip()
            if not stamp:
                raise ValueError
            env["_TURB_DEPLOY_WORKER_PID"] = str(pid)
            env["_TURB_DEPLOY_WORKER_START"] = stamp
        env = _freeze_drain_environment(source, interpreter, env, started)
        files = []
        service_file = env.get("PGSERVICEFILE")
        if service_file or env.get("PGSERVICE") or "service=" in env["DATABASE_URL"]:
            files.append(Path(service_file or Path(env.get("HOME", "")) / ".pg_service.conf"))
            files.append(Path(env.get("PGSYSCONFDIR") or "/etc/postgresql-common") / "pg_service.conf")
        for path in files:
            if path.exists() and path.stat().st_ctime_ns >= started:
                raise ValueError
        current = _unit_properties(unit)
        if int(current["MainPID"]) != pid or _process_start_ns(process) != kernel_started:
            raise ValueError
        if precise and any(type(current.get(key)) is not int or current[key] != properties[key]
                           for key in identity_keys):
            raise ValueError
        return interpreter, env
    except (OSError, subprocess.SubprocessError, StopIteration, IndexError, ValueError, KeyError, TypeError):
        raise DeployError("无法确认现役服务启动时的存储环境", "idle_running_environment_unverified") from None


def _running_roles(source: Path, topology: str) -> dict:
    if topology == "split":
        return {role: _running_execution(source, unit) for role, unit in SPLIT_SERVICES.items()}
    combined = _running_execution(source, SERVICE_NAME)
    return {"web": combined, "worker": combined}


def _active_counts(source: Path, roles=None) -> dict[str, object]:
    """在真实服务存储域内核对任务、许可、租约与资源的活动计数。"""
    roles = roles or _running_roles(source, _detect_topology())
    expected = _idle_probe(source, roles["web"])
    if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected):
        raise DeployError("服务存储域标记无效", "idle_domain_invalid")
    result = _idle_probe(source, roles["worker"], expected)
    if not isinstance(result, dict) or not {
        "registration_jobs", "registration_runs", "operation_tasks", "operation_runs",
        "permits", "leases", "resources",
    } <= result.keys():
        raise DeployError("活动任务与资源计数不完整", "idle_counts_invalid")
    return result


def _require_idle(source: Path, roles=None) -> dict[str, object]:
    counts = _active_counts(source, roles)
    states = ("running", "waiting", "stopping", "cancelling", "settling")
    active = any(
        isinstance(counts.get(table), dict)
        and any(counts[table].get(state, 0) for state in states)
        for table in ("registration_jobs", "registration_runs", "operation_tasks", "operation_runs")
    )
    active = active or any(counts.get(key, 0) for key in ("permits", "leases", "resources"))
    if active:
        raise DeployOracleError("存在活动任务或资源，拒绝切换", "active_work_present")
    return counts


def _wait_for_idle(source: Path, timeout: float, roles=None) -> dict[str, object]:
    deadline = time.monotonic() + timeout
    while True:
        try:
            return _require_idle(source, roles)
        except DeployOracleError as error:
            if error.code != "active_work_present" or time.monotonic() >= deadline:
                raise
            time.sleep(min(1, max(0, deadline - time.monotonic())))


def _service_health(*, timeout: float = 10) -> dict[str, object]:
    session = requests.Session()
    session.trust_env = False
    statuses = {}
    paths = []
    ok = True
    for endpoint in ("healthz", "readyz", "login"):
        response = session.get(f"http://127.0.0.1:{SERVICE_PORT}/{endpoint}", timeout=timeout)
        statuses[endpoint] = response.status_code
        if response.status_code != 200:
            ok = False
            continue
        if endpoint != "login":
            try:
                ok = ok and response.json().get("ok") is True
            except (AttributeError, TypeError, ValueError):
                ok = False
        if ok:
            paths.append(f"/{endpoint}")
    return {"ok": ok, "paths": paths, "statuses": statuses}


def _http_evidence(statuses: dict[str, object]) -> dict[str, object]:
    if "ok" in statuses and "paths" in statuses:
        return statuses
    return {
        "ok": all(status == 200 for status in statuses.values()),
        "paths": [f"/{endpoint}" for endpoint in statuses],
    }


def _no_restart_path(path: str) -> bool:
    return (
        path.startswith("webui/static/")
        or path.endswith(".md")
        or path.startswith(_NON_RUNTIME_PREFIXES)
        or path in _DEPLOY_TOOLS
    )


def _runtime_probe(source: Path, expected: str, pid: int) -> dict:
    try:
        environment = {
            item.decode().split("=", 1)[0]: item.decode().split("=", 1)[1]
            for item in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
            if b"=" in item
        }
        cwd = os.readlink(f"/proc/{pid}/cwd")
    except (OSError, UnicodeDecodeError) as error:
        raise DeployError(f"无法读取服务进程运行时信息: {type(error).__name__}") from error
    if cwd != str(source):
        raise DeployError("服务进程工作目录与 Oracle 源码目录不一致")
    if _git(source, "rev-parse", "HEAD") != expected:
        raise DeployError("服务进程验收时源码版本不一致")
    process_start = subprocess.run(
        ["ps", "-p", str(pid), "-o", "lstart="],
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    ).stdout.strip()
    checker = source / "tools" / "check_runtime.py"
    if not checker.is_file():
        return {"pid": pid, "cwd": cwd, "process_start": process_start}
    command = [
        sys.executable,
        "-B",
        str(checker),
        "--instance-id",
        environment.get("TURB_INSTANCE_ID") or "default",
        "--release",
        expected,
        "--pid",
        str(pid),
        "--process-start",
        process_start,
        "--runtime-dir",
        environment.get("TURB_RUNTIME_DIR") or str(source / "logs" / "run"),
    ]
    probe = subprocess.run(
        command,
        cwd=source,
        env=environment,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if probe.returncode:
        raise DeployError("运行时版本核验失败")
    try:
        details = json.loads(probe.stdout)
    except json.JSONDecodeError as error:
        raise DeployError("运行时核验返回无效结果") from error
    return {"pid": pid, "cwd": cwd, "process_start": process_start, "runtime": details}


def _web_process_probe(source: Path, expected: str, pid: int) -> dict:
    try:
        environment = {
            item.decode().split("=", 1)[0]: item.decode().split("=", 1)[1]
            for item in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
            if b"=" in item
        }
        cwd = os.readlink(f"/proc/{pid}/cwd")
    except (OSError, UnicodeDecodeError) as error:
        raise DeployError(f"无法读取 Web 进程运行时信息: {type(error).__name__}") from error
    if cwd != str(source):
        raise DeployError("Web 进程工作目录与 Oracle 源码目录不一致")
    if _git(source, "rev-parse", "HEAD") != expected:
        raise DeployError("Web 进程验收时源码版本不一致")
    if environment.get("TURB_RUNTIME_MODE") != "web":
        raise DeployError("Web 进程未运行在 web 角色模式")
    process_start = subprocess.run(
        ["ps", "-p", str(pid), "-o", "lstart="],
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    ).stdout.strip()
    runtime_dir = Path(environment.get("TURB_RUNTIME_DIR") or str(source / "logs" / "run"))
    web_marker = runtime_dir / "web.json"
    marker_info = None
    if web_marker.is_file():
        try:
            marker_info = json.loads(web_marker.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise DeployError("Web 角色身份文件损坏") from error
        role_value = marker_info.get("role") or marker_info.get("mode")
        expected_instance = environment.get("TURB_INSTANCE_ID") or "default"
        marker_instance = marker_info.get("instance_id")
        if (
            marker_info.get("pid") != pid
            or marker_info.get("release") != expected
            or role_value != "web"
            or (marker_instance is not None and marker_instance != expected_instance)
        ):
            raise DeployError("Web 角色身份与目标版本不一致")
    return {"pid": pid, "cwd": cwd, "process_start": process_start, "marker": marker_info}


def _stop_unit(service_name: str, *, timeout: float, check_port: bool) -> dict[str, str]:
    previous = _service_state(service_name)
    previous_pid = int(previous.get("MainPID", "0") or 0)
    _systemctl("stop", service_name, timeout=timeout)
    deadline = time.monotonic() + timeout
    state = _service_state(service_name)
    while state.get("MainPID", "0") != "0" and time.monotonic() < deadline:
        time.sleep(0.2)
        state = _service_state(service_name)
    if state.get("MainPID", "0") != "0" or _pid_exists(previous_pid) or (check_port and _port_is_open()):
        raise DeployError("旧服务未完全停止", "service_stop_incomplete")
    if previous_pid and (
        state.get("Result") != "success"
        or state.get("ExecMainStatus") != "0"
    ):
        raise DeployError("systemd 停止结果异常", "service_stop_incomplete")
    return {"previous_pid": str(previous_pid), **state}


def _stop_and_verify(*, timeout: float, topology: str = "combined") -> dict:
    if topology == "split":
        web_state = _stop_unit(WEB_SERVICE_NAME, timeout=timeout, check_port=True)
        worker_state = _stop_unit(WORKER_SERVICE_NAME, timeout=timeout, check_port=False)
        return {"web": web_state, "worker": worker_state}
    return _stop_unit(SERVICE_NAME, timeout=timeout, check_port=True)


def _start_and_verify(*, source: Path, expected: str, timeout: float, topology: str = "combined") -> dict:
    if topology == "split":
        deadline = time.monotonic() + timeout
        _systemctl("start", WORKER_SERVICE_NAME, timeout=min(timeout, 60))
        worker_pid = 0
        worker_probe = None
        last_worker_state: dict[str, str] = {}
        while time.monotonic() < deadline:
            last_worker_state = _service_state(WORKER_SERVICE_NAME)
            pid = int(last_worker_state.get("MainPID", "0") or 0)
            if pid:
                try:
                    probe = _runtime_probe(source, expected, pid)
                    if probe.get("runtime", {}).get("ok") is True:
                        worker_pid = pid
                        worker_probe = probe
                        break
                except (DeployError, OSError, ValueError):
                    pass
            time.sleep(0.5)
        if not worker_pid or worker_probe is None:
            raise DeployError(f"Worker 服务未就绪: pid={last_worker_state.get('MainPID', '0')}")

        _systemctl("start", WEB_SERVICE_NAME, timeout=min(max(1.0, deadline - time.monotonic()), 60))
        last_web_state: dict[str, str] = {}
        while time.monotonic() < deadline:
            last_web_state = _service_state(WEB_SERVICE_NAME)
            web_pid = int(last_web_state.get("MainPID", "0") or 0)
            if web_pid:
                try:
                    health = _service_health(timeout=min(10, max(1.0, deadline - time.monotonic())))
                    http = _http_evidence(health)
                    web_probe = _web_process_probe(source, expected, web_pid)
                    if http["ok"]:
                        return {
                            "pid": web_pid,
                            "worker_pid": worker_pid,
                            "roles": {"web": web_probe, "worker": worker_probe},
                            "http": http,
                            "runtime": worker_probe,
                        }
                except (DeployError, OSError, requests.RequestException, ValueError):
                    pass
            time.sleep(0.5)
        raise DeployError(f"Web 服务未就绪: pid={last_web_state.get('MainPID', '0')}")

    _systemctl("start", SERVICE_NAME, timeout=min(timeout, 60))
    deadline = time.monotonic() + timeout
    last_state: dict[str, str] = {}
    while time.monotonic() < deadline:
        last_state = _service_state()
        pid = int(last_state.get("MainPID", "0") or 0)
        if pid:
            try:
                health = _service_health(timeout=min(10, timeout))
                runtime = _runtime_probe(source, expected, pid)
                http = _http_evidence(health)
                if http["ok"]:
                    return {"pid": pid, "http": http, "runtime": runtime}
            except (DeployError, OSError, requests.RequestException, ValueError):
                pass
        time.sleep(0.5)
    raise DeployError(f"新服务未就绪: pid={last_state.get('MainPID', '0')}")


def _bus_call(path: str, interface: str, method: str, *arguments):
    """以结构化属性读取已加载 unit 和 drop-in，原始输出只在内存内使用。"""
    try:
        result = subprocess.run(
            ["busctl", "--system", "--json=short", "call", "org.freedesktop.systemd1",
             path, interface, method, "s", *arguments],
            capture_output=True, timeout=10, check=True,
        )
        return json.loads(result.stdout)["data"][0]
    except (OSError, subprocess.SubprocessError, ValueError, IndexError, KeyError, TypeError):
        raise DeployError("读取服务有效配置失败", "diagnostic_migration_unit_configuration_failed") from None


def _properties(path, interface):
    fields = _bus_call(path, "org.freedesktop.DBus.Properties", "GetAll", interface)
    return {key: value["data"] for key, value in fields.items()}


def _unit_properties(unit: str) -> dict:
    manager = "/org/freedesktop/systemd1"
    interface = "org.freedesktop.systemd1.Manager"
    unit_path = _bus_call(manager, interface, "GetUnit", unit)
    values = _properties(unit_path, "org.freedesktop.systemd1.Service")
    # Manager.Environment 是发给所有 unit 的全局块，未必等于 PID 1 自身的环境。
    values["ManagerEnvironment"] = _properties(manager, interface).get("Environment", [])
    passed = set(values.get("PassEnvironment", []))
    if passed:
        try:
            inherited = (os.fsdecode(entry) for entry in Path("/proc/1/environ").read_bytes().split(b"\0"))
            values["PassedEnvironment"] = [entry for entry in inherited if entry.partition("=")[0] in passed]
        except OSError:
            raise DeployError("无法核对 unit 指定的 PassEnvironment", "diagnostic_migration_pass_environment_unavailable") from None
    return values


def _environment_file(path: Path) -> dict:
    """按 EnvironmentFile 的引号和续行规则取值，保留字面量及赋值顺序。"""
    text = path.read_text(encoding="utf-8")
    assignment = re.compile(r"^[ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*=", re.MULTILINE)
    result = {}
    pos = 0
    while match := assignment.search(text, pos):
        pos = match.end()
        value = []
        significant = 0
        state = "initial"
        while pos < len(text):
            char = text[pos]
            pos += 1
            if state in {"initial", "bare"} and char == "\n":
                break
            if state == "initial":
                if char in " \t\r":
                    continue
                if char in {"'", '"'}:
                    state = char
                    continue
                state = "bare"
            elif state in {"'", '"'} and char == state:
                state = "initial"
                continue
            if char == "\\" and state != "'":
                if pos >= len(text):
                    break
                char = text[pos]
                pos += 1
                if char == "\n":
                    continue
                if state == '"' and char not in '"`$\\':
                    value.append("\\")
            elif state == "bare" and char in " \t\r":
                value.append(char)
                continue
            value.append(char)
            significant = len(value)
        result[match[1]] = "".join(value[:significant])
    return result


def _unit_execution(unit: str) -> tuple[str, dict]:
    props = _unit_properties(unit)
    try:
        interpreter = props["ExecStart"][0][0]
        if not Path(interpreter).is_absolute():
            raise ValueError
        env = dict(entry.split("=", 1) for entry in props.get("ManagerEnvironment", []))
        if props.get("User"):
            import pwd
            user = props["User"]
            account = pwd.getpwuid(int(user)) if user.isdecimal() else pwd.getpwnam(user)
            env["USER"] = account.pw_name
            if props.get("SetLoginEnvironment", True):
                env.update(HOME=account.pw_dir, LOGNAME=account.pw_name, SHELL=account.pw_shell)
        for key in ("PassedEnvironment", "Environment"):
            env.update(entry.split("=", 1) for entry in props.get(key, []))
        for filename, optional in props.get("EnvironmentFiles", []):
            matches = sorted(glob.glob(filename)) if glob.has_magic(filename) else [filename]
            if not matches and not optional:
                raise FileNotFoundError
            for filename in matches:
                try:
                    env.update(_environment_file(Path(filename)))
                except (OSError, UnicodeError):
                    if not optional:
                        raise
        for entry in props.get("UnsetEnvironment", []):
            key, equal, value = entry.partition("=")
            if not equal or env.get(key) == value:
                env.pop(key, None)
        return interpreter, env
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        raise DeployError("服务环境或解释器不可用", "diagnostic_migration_unit_configuration_invalid") from None


def _role_executions(topology: str) -> dict:
    if topology == "split":
        return {role: _unit_execution(unit) for role, unit in SPLIT_SERVICES.items()}
    combined = _unit_execution(SERVICE_NAME)
    return {"web": combined, "worker": combined}


def _migrate_target(source: Path, topology: str, timeout: float) -> dict:
    # SSH 注入部署引擎早于目标 checkout。此处只在快进完成后按目标绝对路径载入。
    helper = source / "tools" / "deploy_diagnostics.py"
    if not helper.is_file():
        if any((source / "tools/migrations").glob("migrate_operation_diagnostic*.py")):
            raise DeployError("目标代码缺少诊断迁移入口", "diagnostic_migration_helper_missing")
        return {}
    roles = _role_executions(topology)
    module = runpy.run_path(str(helper))
    try:
        return module["migrate_release"](source, roles, timeout=timeout)
    except RuntimeError as exc:
        code = str(exc)
        if not re.fullmatch(r"diagnostic_migration_[a-z0-9_]+", code):
            code = "diagnostic_migration_failed"
        raise DeployError("目标诊断迁移未通过", code) from None


def _file_hash(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _backup_receipt(*, source: Path, receipt_dir: Path, old_commit: str, topology: str = "combined") -> None:
    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt_dir.chmod(0o700)
    archive = receipt_dir / "source-before.tar"
    result = subprocess.run(
        ["git", "-C", str(source), "archive", "--format=tar", "-o", str(archive), old_commit],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode:
        raise DeployError("无法保存部署前源码备份")
    archive.chmod(0o600)
    manager = receipt_dir / "manager-config.txt"
    if topology == "split":
        units_text = "\n\n".join(
            _systemctl("cat", unit) for unit in (WEB_SERVICE_NAME, WORKER_SERVICE_NAME)
        )
    else:
        units_text = _systemctl("cat", SERVICE_NAME)
    manager.write_text(units_text, encoding="utf-8")
    manager.chmod(0o600)


def _restore_old_tree(*, source: Path, old_commit: str, target: str) -> str | None:
    """仅对未被并发修改的 checkout 应用反向补丁并留下恢复提交。"""
    if _git(source, "rev-parse", "HEAD") != target:
        return None
    if _git(source, "status", "--porcelain", "--untracked-files=all"):
        return None
    if target == old_commit:
        return old_commit
    old_tree = _git(source, "rev-parse", f"{old_commit}^{{tree}}")
    patch = subprocess.run(
        ["git", "-C", str(source), "diff", "--binary", target, old_commit],
        capture_output=True,
        timeout=60,
    )
    if patch.returncode:
        return None
    applied = subprocess.run(
        ["git", "-C", str(source), "apply", "--index"],
        input=patch.stdout,
        capture_output=True,
        timeout=60,
    )
    if applied.returncode or _git(source, "write-tree") != old_tree:
        return None
    commit = subprocess.run(
        [
            "git",
            "-C",
            str(source),
            "-c",
            "user.name=turb-deploy",
            "-c",
            "user.email=turb-deploy@localhost",
            "commit",
            "--no-verify",
            "-m",
            "fix(deploy): 恢复 Oracle 发布前代码",
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if commit.returncode:
        return None
    restored = _git(source, "rev-parse", "HEAD")
    return restored if _git(source, "rev-parse", "HEAD^{tree}") == old_tree else None


def _write_receipt(receipt_dir: Path, receipt: dict) -> None:
    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt_dir.chmod(0o700)
    path = receipt_dir / "deployment-receipt.json"
    path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    path.chmod(0o600)


def _event(receipt: dict, name: str, **details: object) -> None:
    receipt["events"].append(
        {
            "at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(),
            "event": name,
            **details,
        }
    )


def deploy_oracle(
    *,
    source: Path,
    revision: str,
    receipt_dir: Path,
    timeout: float = 180,
    action: str = "restart",
    topology: str | None = None,
) -> dict:
    """在 Oracle 当前 checkout 上执行受控快进部署并返回脱敏回执。"""
    if action not in {"restart", "static", "noop"}:
        raise DeployOracleError("action 必须是 restart、static 或 noop", "invalid_action")
    source = Path(source).resolve()
    receipt_dir = Path(receipt_dir)
    active_topology = "combined"
    receipt: dict = {
        "action": action,
        "source": str(source),
        "topology": active_topology,
        "service": SERVICE_NAME,
        "revision": revision,
        "engine_receipt": str(receipt_dir / "deployment-receipt.json"),
        "restarted": False,
        "events": [],
    }
    service_may_be_stopped = False
    merged = False
    recovery_done = False
    migrations_pending = False
    try:
        _write_receipt(receipt_dir, receipt)
        env_hash = _file_hash(source / ".env")
        if _git(source, "status", "--porcelain", "--untracked-files=all"):
            raise DeployOracleError("Oracle 工作区不干净，拒绝部署", "dirty_worktree")
        old_commit = _git(source, "rev-parse", "HEAD")
        receipt["old_commit"] = old_commit
        try:
            target = _git(source, "rev-parse", "--verify", f"{revision}^{{commit}}")
        except DeployOracleError as error:
            raise DeployOracleError("目标 revision 不存在或不是提交", "revision_invalid") from error
        try:
            _git(source, "merge-base", "--is-ancestor", "HEAD", target)
        except DeployOracleError as error:
            raise DeployOracleError("目标提交不可快进", "not_fast_forward") from error
        changed = [path for path in _git(source, "diff", "--name-only", "HEAD", target).splitlines() if path]
        if action in {"static", "noop"} and any(
            not _no_restart_path(path) for path in changed
        ):
            raise DeployOracleError(
                "静态或 noop 部署只能包含静态资源、文档、测试和部署工具",
                "runtime_change",
            )
        if ".env" in changed:
            raise DeployOracleError("目标提交包含 .env 变更，拒绝部署", "env_change")
        active_topology = topology or _detect_topology()
        receipt["topology"] = active_topology
        if active_topology == "split":
            receipt["services"] = dict(SPLIT_SERVICES)
            receipt.pop("service", None)
        receipt["target_commit"] = target
        receipt["changed_paths"] = changed
        if active_topology == "split":
            _backup_receipt(source=source, receipt_dir=receipt_dir, old_commit=old_commit, topology="split")
        else:
            _backup_receipt(source=source, receipt_dir=receipt_dir, old_commit=old_commit)
        _event(receipt, "部署前检查通过", old_commit=old_commit, target_commit=target, topology=active_topology)
        _write_receipt(receipt_dir, receipt)

        if action == "restart":
            running = _running_roles(source, active_topology)
            _wait_for_idle(source, timeout, running)
            if running != _running_roles(source, active_topology):
                raise DeployError("排空期间现役角色发生变化", "idle_running_environment_changed")
            service_may_be_stopped = True
            if active_topology == "split":
                _stop_and_verify(timeout=timeout, topology="split")
            else:
                _stop_and_verify(timeout=timeout)
            _require_idle(source, running)
        if _git(source, "rev-parse", "HEAD") != old_commit or _git(
            source, "status", "--porcelain", "--untracked-files=all"
        ):
            raise DeployOracleError("排空期间源码树发生变化，拒绝合并", "checkout_changed")
        _git(source, "merge", "--ff-only", target)
        merged = True
        if _file_hash(source / ".env") != env_hash:
            raise DeployError("部署意外修改了 .env")
        if action in {"static", "noop"}:
            statuses = _service_health(timeout=min(10, timeout))
            receipt["http"] = _http_evidence(statuses)
            if not receipt["http"]["ok"]:
                raise DeployOracleError("不重启部署后的现有服务健康检查失败", "health_check")
        else:
            migrations_pending = True
            migrations = _migrate_target(source, active_topology, timeout)
            migrations_pending = False
            if migrations:
                receipt["diagnostic_migrations"] = migrations
            if active_topology == "split":
                started = _start_and_verify(source=source, expected=target, timeout=timeout, topology="split")
            else:
                started = _start_and_verify(source=source, expected=target, timeout=timeout)
            receipt.update(
                restarted=True,
                backend_commit=target,
                http=started["http"],
                service_pid=started["pid"],
                runtime=started["runtime"],
            )
            if "worker_pid" in started:
                receipt["worker_pid"] = started["worker_pid"]
            if "roles" in started:
                receipt["roles"] = started["roles"]
        receipt["status"] = "succeeded"
        _event(receipt, "Oracle 部署完成", commit=target)
        _write_receipt(receipt_dir, receipt)
        return receipt
    except Exception as error:
        receipt["status"] = "failed"
        receipt["error"] = type(error).__name__
        receipt["reason"] = str(error)[:240]
        if merged and action == "restart":
            receipt["code_restored"] = False
            receipt["manual_restore_required"] = True
            restored = None
            try:
                if active_topology == "split":
                    _stop_and_verify(timeout=timeout, topology="split")
                else:
                    _stop_and_verify(timeout=timeout)
                restored = _restore_old_tree(
                    source=source, old_commit=receipt["old_commit"], target=receipt["target_commit"]
                )
                # checkout 已提前快进时，恢复同一目标不能作为迁移失败后的回退。
                if restored and (not migrations_pending or restored != receipt["target_commit"]):
                    receipt["code_restored"] = True
                    receipt["restored_commit"] = restored
                    if active_topology == "split":
                        _start_and_verify(source=source, expected=restored, timeout=timeout, topology="split")
                    else:
                        _start_and_verify(source=source, expected=restored, timeout=timeout)
                    receipt["manual_restore_required"] = False
                    receipt["recovery_start"] = "restored_and_started"
                    recovery_done = True
            except Exception:
                pass
        if action == "restart" and service_may_be_stopped:
            receipt["recovery_attempted"] = True
            if not recovery_done and (not migrations_pending or receipt.get("code_restored")):
                try:
                    if active_topology == "split":
                        _start_and_verify(
                            source=source,
                            expected=_git(source, "rev-parse", "HEAD"),
                            timeout=timeout,
                            topology="split",
                        )
                    else:
                        _systemctl("start", SERVICE_NAME, timeout=min(timeout, 60))
                    receipt["recovery_start"] = "attempted"
                except Exception:
                    receipt["recovery_start"] = "failed"
        _event(receipt, "部署未完成", error=receipt["error"])
        _write_receipt(receipt_dir, receipt)
        if isinstance(error, DeployError):
            raise
        raise DeployError(f"部署失败: {type(error).__name__}") from error
