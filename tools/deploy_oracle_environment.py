"""systemd 环境与迁移门禁；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path

from tools import deploy_oracle as api


def _bus_call(path: str, interface: str, method: str, *arguments):
    """以结构化属性读取已加载 unit 和 drop-in，原始输出只在内存内使用。"""
    try:
        result = api.subprocess.run(
            ["busctl", "--system", "--json=short", "call", "org.freedesktop.systemd1",
             path, interface, method, "s", *arguments],
            capture_output=True, timeout=10, check=True,
        )
        return api.json.loads(result.stdout)["data"][0]
    except (OSError, api.subprocess.SubprocessError, ValueError, IndexError, KeyError, TypeError):
        raise api.DeployError("读取服务有效配置失败", "diagnostic_migration_unit_configuration_failed") from None


def _properties(path, interface):
    fields = api._bus_call(path, "org.freedesktop.DBus.Properties", "GetAll", interface)
    return {key: value["data"] for key, value in fields.items()}


def _unit_properties(unit: str) -> dict:
    manager = "/org/freedesktop/systemd1"
    interface = "org.freedesktop.systemd1.Manager"
    unit_path = api._bus_call(manager, interface, "GetUnit", unit)
    values = api._properties(unit_path, "org.freedesktop.systemd1.Service")
    # Manager.Environment 是发给所有 unit 的全局块，未必等于 PID 1 自身的环境。
    values["ManagerEnvironment"] = api._properties(manager, interface).get("Environment", [])
    passed = set(values.get("PassEnvironment", []))
    if passed:
        try:
            inherited = (api.os.fsdecode(entry) for entry in api.Path("/proc/1/environ").read_bytes().split(b"\0"))
            values["PassedEnvironment"] = [entry for entry in inherited if entry.partition("=")[0] in passed]
        except OSError:
            raise api.DeployError("无法核对 unit 指定的 PassEnvironment", "diagnostic_migration_pass_environment_unavailable") from None
    return values


def _environment_file(path: Path) -> dict:
    """按 EnvironmentFile 的引号和续行规则取值，保留字面量及赋值顺序。"""
    text = path.read_text(encoding="utf-8")
    assignment = api.re.compile(r"^[ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*=", api.re.MULTILINE)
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
    props = api._unit_properties(unit)
    try:
        interpreter = props["ExecStart"][0][0]
        if not api.Path(interpreter).is_absolute():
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
            matches = sorted(api.glob.glob(filename)) if api.glob.has_magic(filename) else [filename]
            if not matches and not optional:
                raise FileNotFoundError
            for filename in matches:
                try:
                    env.update(api._environment_file(api.Path(filename)))
                except (OSError, UnicodeError):
                    if not optional:
                        raise
        for entry in props.get("UnsetEnvironment", []):
            key, equal, value = entry.partition("=")
            if not equal or env.get(key) == value:
                env.pop(key, None)
        return interpreter, env
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        raise api.DeployError("服务环境或解释器不可用", "diagnostic_migration_unit_configuration_invalid") from None


def _role_executions(topology: str) -> dict:
    if topology == "split":
        return {role: api._unit_execution(unit) for role, unit in api.SPLIT_SERVICES.items()}
    combined = api._unit_execution(api.SERVICE_NAME)
    return {"web": combined, "worker": combined}


def _migrate_target(source: Path, topology: str, timeout: float) -> dict:
    # SSH 注入部署引擎早于目标 checkout。此处只在快进完成后按目标绝对路径载入。
    helper = source / "tools" / "deploy_diagnostics.py"
    if not helper.is_file():
        if any((source / "tools/migrations").glob("migrate_operation_diagnostic*.py")):
            raise api.DeployError("目标代码缺少诊断迁移入口", "diagnostic_migration_helper_missing")
        return {}
    roles = api._role_executions(topology)
    module = api.runpy.run_path(str(helper))
    try:
        return module["migrate_release"](source, roles, timeout=timeout)
    except RuntimeError as exc:
        code = str(exc)
        if not api.re.fullmatch(r"diagnostic_migration_[a-z0-9_]+", code):
            code = "diagnostic_migration_failed"
        raise api.DeployError("目标诊断迁移未通过", code) from None
