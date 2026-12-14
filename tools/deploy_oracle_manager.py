"""systemd 停启控制；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path

from tools import deploy_oracle as api


def _git(source: Path, *args: str, timeout: float = 30) -> str:
    result = api.subprocess.run(
        ["git", "-C", str(source), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[:240]
        raise api.DeployError(f"Git 操作失败: {' '.join(args)}: {detail}", "git_failed")
    return result.stdout.strip()


def _systemctl(*args: str, timeout: float = 30) -> str:
    prefix = ["sudo", "-n"] if args and args[0] in {"start", "stop", "restart"} else []
    result = api.subprocess.run(
        [*prefix, "systemctl", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[:240]
        raise api.DeployError(f"systemd 操作失败: {' '.join(args)}: {detail}", "manager_failed")
    return result.stdout


def _detect_topology() -> str:
    """只读探测 Oracle 当前安装的 systemd 拓扑（split 或 combined）。"""
    loaded: dict[str, bool] = {}
    for role, unit in api.SPLIT_SERVICES.items():
        try:
            result = api.subprocess.run(
                ["systemctl", "show", unit, "--property=LoadState", "--value"],
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (OSError, api.subprocess.SubprocessError):
            return "combined"
        if result.returncode:
            return "combined"
        loaded[role] = result.stdout.strip() == "loaded"
    if all(loaded.values()):
        return "split"
    if any(loaded.values()):
        raise api.DeployOracleError("Oracle 双进程服务安装不完整", "oracle_split_services_incomplete")
    return "combined"


def _service_state(service_name: str = api.SERVICE_NAME) -> dict[str, str]:
    output = api._systemctl(
        "show",
        service_name,
        "--property=MainPID,Result,ExecMainCode,ExecMainStatus,ActiveState,SubState",
    )
    return dict(line.split("=", 1) for line in output.splitlines() if "=" in line)


def _pid_exists(pid: int) -> bool:
    return bool(pid) and api.Path(f"/proc/{pid}").exists()


def _port_is_open() -> bool:
    with api.socket.socket() as connection:
        connection.settimeout(0.5)
        return connection.connect_ex(("127.0.0.1", api.SERVICE_PORT)) == 0


def _stop_unit(service_name: str, *, timeout: float, check_port: bool) -> dict[str, str]:
    previous = api._service_state(service_name)
    previous_pid = int(previous.get("MainPID", "0") or 0)
    api._systemctl("stop", service_name, timeout=timeout)
    deadline = api.time.monotonic() + timeout
    state = api._service_state(service_name)
    while state.get("MainPID", "0") != "0" and api.time.monotonic() < deadline:
        api.time.sleep(0.2)
        state = api._service_state(service_name)
    if state.get("MainPID", "0") != "0" or api._pid_exists(previous_pid) or (check_port and api._port_is_open()):
        raise api.DeployError("旧服务未完全停止", "service_stop_incomplete")
    if previous_pid and (
        state.get("Result") != "success"
        or state.get("ExecMainStatus") != "0"
    ):
        raise api.DeployError("systemd 停止结果异常", "service_stop_incomplete")
    return {"previous_pid": str(previous_pid), **state}


def _stop_and_verify(*, timeout: float, topology: str = "combined") -> dict:
    if topology == "split":
        web_state = api._stop_unit(api.WEB_SERVICE_NAME, timeout=timeout, check_port=True)
        worker_state = api._stop_unit(api.WORKER_SERVICE_NAME, timeout=timeout, check_port=False)
        return {"web": web_state, "worker": worker_state}
    return api._stop_unit(api.SERVICE_NAME, timeout=timeout, check_port=True)


def _start_and_verify(*, source: Path, expected: str, timeout: float, topology: str = "combined") -> dict:
    if topology == "split":
        deadline = api.time.monotonic() + timeout
        api._systemctl("start", api.WORKER_SERVICE_NAME, timeout=min(timeout, 60))
        worker_pid = 0
        worker_probe = None
        last_worker_state: dict[str, str] = {}
        while api.time.monotonic() < deadline:
            last_worker_state = api._service_state(api.WORKER_SERVICE_NAME)
            pid = int(last_worker_state.get("MainPID", "0") or 0)
            if pid:
                try:
                    probe = api._runtime_probe(source, expected, pid)
                    if probe.get("runtime", {}).get("ok") is True:
                        worker_pid = pid
                        worker_probe = probe
                        break
                except (api.DeployError, OSError, ValueError):
                    pass
            api.time.sleep(0.5)
        if not worker_pid or worker_probe is None:
            raise api.DeployError(f"Worker 服务未就绪: pid={last_worker_state.get('MainPID', '0')}")

        api._systemctl("start", api.WEB_SERVICE_NAME, timeout=min(max(1.0, deadline - api.time.monotonic()), 60))
        last_web_state: dict[str, str] = {}
        while api.time.monotonic() < deadline:
            last_web_state = api._service_state(api.WEB_SERVICE_NAME)
            web_pid = int(last_web_state.get("MainPID", "0") or 0)
            if web_pid:
                try:
                    health = api._service_health(timeout=min(10, max(1.0, deadline - api.time.monotonic())))
                    http = api._http_evidence(health)
                    web_probe = api._web_process_probe(source, expected, web_pid)
                    if http["ok"]:
                        return {
                            "pid": web_pid,
                            "worker_pid": worker_pid,
                            "roles": {"web": web_probe, "worker": worker_probe},
                            "http": http,
                            "runtime": worker_probe,
                        }
                except (api.DeployError, OSError, api.requests.RequestException, ValueError):
                    pass
            api.time.sleep(0.5)
        raise api.DeployError(f"Web 服务未就绪: pid={last_web_state.get('MainPID', '0')}")

    api._systemctl("start", api.SERVICE_NAME, timeout=min(timeout, 60))
    deadline = api.time.monotonic() + timeout
    last_state: dict[str, str] = {}
    while api.time.monotonic() < deadline:
        last_state = api._service_state()
        pid = int(last_state.get("MainPID", "0") or 0)
        if pid:
            try:
                health = api._service_health(timeout=min(10, timeout))
                runtime = api._runtime_probe(source, expected, pid)
                http = api._http_evidence(health)
                if http["ok"]:
                    return {"pid": pid, "http": http, "runtime": runtime}
            except (api.DeployError, OSError, api.requests.RequestException, ValueError):
                pass
        api.time.sleep(0.5)
    raise api.DeployError(f"新服务未就绪: pid={last_state.get('MainPID', '0')}")
