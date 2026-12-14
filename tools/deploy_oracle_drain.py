"""现役环境快照与排空；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path

from tools import deploy_oracle as api


def _storage_probe_source():
    return (api.Path(__file__).resolve().parents[1] /
            "core/storage/maintenance/deployment_probe.py").read_text(encoding="utf-8")


def _idle_probe(source, execution, expected=""):
    interpreter, environment = execution
    try:
        completed = api.subprocess.run(
            [str(interpreter), "-I", "-B", "-c", api._storage_probe_source(), expected],
            cwd=source, env=environment, capture_output=True, timeout=45,
        )
        if completed.returncode == 4:
            raise api.DeployError("现役 worker 与数据库登记实例不一致", "idle_worker_identity_mismatch")
        if completed.returncode == 3:
            raise api.DeployError("双角色排空数据库或 schema 不一致", "idle_role_domain_mismatch")
        if completed.returncode:
            raise ValueError
        return api.json.loads(completed.stdout)
    except (OSError, api.subprocess.SubprocessError, ValueError):
        raise api.DeployError("读取角色排空存储域失败", "idle_database_probe_failed") from None


def _process_start_ns(process: Path) -> int:
    # /proc/PID/stat 的 comm 可含空格和括号，第 22 个字段是自开机以来的启动 tick。
    fields = (process / "stat").read_text().rsplit(")", 1)[1].split()
    ticks = int(fields[19])
    boot = next(int(line.split()[1]) for line in (api._PROC / "stat").read_text().splitlines()
                if line.startswith("btime "))
    return boot * 10**9 + ticks * 10**9 // api.os.sysconf("SC_CLK_TCK")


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
    result = api.subprocess.run([interpreter, "-I", "-B", "-c", program], cwd=source, env=env,
                            capture_output=True, timeout=10, check=True)
    return api.json.loads(result.stdout) is True


def _freeze_drain_environment(source: Path, interpreter: str, env: dict, started: int) -> dict:
    """只补齐能够确认的启动存储值，排空期间不再重读可变 bootstrap。"""
    captured = dict(env)
    disabled = str(env.get("PYTHON_DOTENV_DISABLED", "")).strip().lower() in {"1", "true", "yes", "on", "y"}
    if not disabled:
        bootstrap = api.Path(env.get("TURB_BOOTSTRAP_ENV_FILE") or source / ".env")
        if not bootstrap.is_absolute():
            raise ValueError
        if bootstrap.exists():
            before = bootstrap.stat()
            if before.st_ctime_ns >= started:
                if not api._DRAIN_STORAGE_KEYS <= env.keys() or not api._connection_target_fixed(source, interpreter, env):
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
            result = api.subprocess.run(
                [interpreter, "-I", "-B", "-c", program, api.json.dumps(sorted(api._DRAIN_STORAGE_KEYS))],
                cwd=source, env=env, capture_output=True, timeout=10, check=True,
            )
            values = api.json.loads(result.stdout)
            if not isinstance(values, dict) or any(not isinstance(k, str) or not isinstance(v, str)
                                                  for k, v in values.items()):
                raise ValueError
            after = bootstrap.stat()
            if (before.st_dev, before.st_ino, before.st_size, before.st_ctime_ns) != (
                after.st_dev, after.st_ino, after.st_size, after.st_ctime_ns
            ):
                raise ValueError
            for key in list(captured):
                if key in api._DRAIN_STORAGE_KEYS or key.startswith("PG"):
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
        properties = api._unit_properties(unit)
        pid = int(properties["MainPID"])
        if pid <= 0:
            raise ValueError
        process = api._PROC / str(pid)
        if (process / "cwd").resolve(strict=True) != source:
            raise ValueError
        interpreter = api.os.fsdecode((process / "cmdline").read_bytes().split(b"\0", 1)[0])
        if not api.Path(interpreter).is_absolute():
            raise ValueError
        env = dict(api.os.fsdecode(value).split("=", 1)
                   for value in (process / "environ").read_bytes().split(b"\0") if b"=" in value)
        if not env.get("DATABASE_URL"):
            raise ValueError
        kernel_started = api._process_start_ns(process)
        identity_keys = ("ExecMainPID", "ExecMainStartTimestamp", "ExecMainStartTimestampMonotonic")
        precise = (
            all(type(properties.get(key)) is int for key in identity_keys)
            and properties["ExecMainPID"] == pid
            and 0 < properties["ExecMainStartTimestamp"] * 1000 <= api.time.time_ns()
            and 0 < properties["ExecMainStartTimestampMonotonic"] * 1000 <= api.time.monotonic_ns()
        )
        # systemd 的双时钟属性是机器微秒值；/proc btime 只有整秒精度，
        # 仍保留其启动身份核验与保守回退，不用时间容差放宽文件变更检查。
        started = properties["ExecMainStartTimestamp"] * 1000 if precise else kernel_started
        if unit != api.WEB_SERVICE_NAME:
            stamp = api.subprocess.run(["ps", "-p", str(pid), "-o", "lstart="], capture_output=True,
                                   check=True, timeout=5, text=True).stdout.strip()
            if not stamp:
                raise ValueError
            env["_TURB_DEPLOY_WORKER_PID"] = str(pid)
            env["_TURB_DEPLOY_WORKER_START"] = stamp
        env = api._freeze_drain_environment(source, interpreter, env, started)
        files = []
        service_file = env.get("PGSERVICEFILE")
        if service_file or env.get("PGSERVICE") or "service=" in env["DATABASE_URL"]:
            files.append(api.Path(service_file or api.Path(env.get("HOME", "")) / ".pg_service.conf"))
            files.append(api.Path(env.get("PGSYSCONFDIR") or "/etc/postgresql-common") / "pg_service.conf")
        for path in files:
            if path.exists() and path.stat().st_ctime_ns >= started:
                raise ValueError
        current = api._unit_properties(unit)
        if int(current["MainPID"]) != pid or api._process_start_ns(process) != kernel_started:
            raise ValueError
        if precise and any(type(current.get(key)) is not int or current[key] != properties[key]
                           for key in identity_keys):
            raise ValueError
        return interpreter, env
    except (OSError, api.subprocess.SubprocessError, StopIteration, IndexError, ValueError, KeyError, TypeError):
        raise api.DeployError("无法确认现役服务启动时的存储环境", "idle_running_environment_unverified") from None


def _running_roles(source: Path, topology: str) -> dict:
    if topology == "split":
        return {role: api._running_execution(source, unit) for role, unit in api.SPLIT_SERVICES.items()}
    combined = api._running_execution(source, api.SERVICE_NAME)
    return {"web": combined, "worker": combined}


def _active_counts(source: Path, roles=None) -> dict[str, object]:
    """在真实服务存储域内核对任务、许可、租约与资源的活动计数。"""
    roles = roles or api._running_roles(source, api._detect_topology())
    expected = api._idle_probe(source, roles["web"])
    if not isinstance(expected, str) or not api.re.fullmatch("[0-9a-f]{64}", expected):
        raise api.DeployError("服务存储域标记无效", "idle_domain_invalid")
    result = api._idle_probe(source, roles["worker"], expected)
    if not isinstance(result, dict) or not {
        "registration_jobs", "registration_runs", "operation_tasks", "operation_runs",
        "permits", "leases", "resources",
    } <= result.keys():
        raise api.DeployError("活动任务与资源计数不完整", "idle_counts_invalid")
    return result


def _require_idle(source: Path, roles=None) -> dict[str, object]:
    counts = api._active_counts(source, roles)
    states = ("running", "waiting", "stopping", "cancelling", "settling")
    active = any(
        isinstance(counts.get(table), dict)
        and any(counts[table].get(state, 0) for state in states)
        for table in ("registration_jobs", "registration_runs", "operation_tasks", "operation_runs")
    )
    active = active or any(counts.get(key, 0) for key in ("permits", "leases", "resources"))
    if active:
        raise api.DeployOracleError("存在活动任务或资源，拒绝切换", "active_work_present")
    return counts


def _wait_for_idle(source: Path, timeout: float, roles=None) -> dict[str, object]:
    deadline = api.time.monotonic() + timeout
    while True:
        try:
            return api._require_idle(source, roles)
        except api.DeployOracleError as error:
            if error.code != "active_work_present" or api.time.monotonic() >= deadline:
                raise
            api.time.sleep(min(1, max(0, deadline - api.time.monotonic())))
