"""运行身份与健康核验；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path

from tools import deploy_oracle as api


def _service_health(*, timeout: float = 10) -> dict[str, object]:
    session = api.requests.Session()
    session.trust_env = False
    statuses = {}
    paths = []
    ok = True
    for endpoint in ("healthz", "readyz", "login"):
        response = session.get(f"http://127.0.0.1:{api.SERVICE_PORT}/{endpoint}", timeout=timeout)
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
        or path.startswith(api._NON_RUNTIME_PREFIXES)
        or path in api._DEPLOY_TOOLS
    )


def _runtime_probe(source: Path, expected: str, pid: int) -> dict:
    try:
        environment = {
            item.decode().split("=", 1)[0]: item.decode().split("=", 1)[1]
            for item in api.Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
            if b"=" in item
        }
        cwd = api.os.readlink(f"/proc/{pid}/cwd")
    except (OSError, UnicodeDecodeError) as error:
        raise api.DeployError(f"无法读取服务进程运行时信息: {type(error).__name__}") from error
    if cwd != str(source):
        raise api.DeployError("服务进程工作目录与 Oracle 源码目录不一致")
    if api._git(source, "rev-parse", "HEAD") != expected:
        raise api.DeployError("服务进程验收时源码版本不一致")
    process_start = api.subprocess.run(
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
        api.sys.executable,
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
    probe = api.subprocess.run(
        command,
        cwd=source,
        env=environment,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if probe.returncode:
        raise api.DeployError("运行时版本核验失败")
    try:
        details = api.json.loads(probe.stdout)
    except api.json.JSONDecodeError as error:
        raise api.DeployError("运行时核验返回无效结果") from error
    return {"pid": pid, "cwd": cwd, "process_start": process_start, "runtime": details}


def _web_process_probe(source: Path, expected: str, pid: int) -> dict:
    try:
        environment = {
            item.decode().split("=", 1)[0]: item.decode().split("=", 1)[1]
            for item in api.Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
            if b"=" in item
        }
        cwd = api.os.readlink(f"/proc/{pid}/cwd")
    except (OSError, UnicodeDecodeError) as error:
        raise api.DeployError(f"无法读取 Web 进程运行时信息: {type(error).__name__}") from error
    if cwd != str(source):
        raise api.DeployError("Web 进程工作目录与 Oracle 源码目录不一致")
    if api._git(source, "rev-parse", "HEAD") != expected:
        raise api.DeployError("Web 进程验收时源码版本不一致")
    if environment.get("TURB_RUNTIME_MODE") != "web":
        raise api.DeployError("Web 进程未运行在 web 角色模式")
    process_start = api.subprocess.run(
        ["ps", "-p", str(pid), "-o", "lstart="],
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    ).stdout.strip()
    runtime_dir = api.Path(environment.get("TURB_RUNTIME_DIR") or str(source / "logs" / "run"))
    web_marker = runtime_dir / "web.json"
    marker_info = None
    if web_marker.is_file():
        try:
            marker_info = api.json.loads(web_marker.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise api.DeployError("Web 角色身份文件损坏") from error
        role_value = marker_info.get("role") or marker_info.get("mode")
        expected_instance = environment.get("TURB_INSTANCE_ID") or "default"
        marker_instance = marker_info.get("instance_id")
        if (
            marker_info.get("pid") != pid
            or marker_info.get("release") != expected
            or role_value != "web"
            or (marker_instance is not None and marker_instance != expected_instance)
        ):
            raise api.DeployError("Web 角色身份与目标版本不一致")
    return {"pid": pid, "cwd": cwd, "process_start": process_start, "marker": marker_info}
