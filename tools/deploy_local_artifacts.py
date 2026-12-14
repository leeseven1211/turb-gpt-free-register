"""产物与 plist 操作；运行依赖经原部署入口读取，保留动态替换契约。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from tools import deploy_local as api


def _fail(code: str) -> None:
    raise api.DeployError(code)


def _run_command(
    arguments: list[str],
    *,
    timeout: float = 20.0,
    env: dict[str, str] | None = None,
    cwd: Path | None = None,
) -> api.subprocess.CompletedProcess[str]:
    try:
        return api.subprocess.run(
            arguments, capture_output=True, text=True, timeout=max(0.1, timeout),
            env=env, cwd=cwd,
        )
    except (OSError, api.subprocess.SubprocessError) as exc:
        raise api.DeployLocalError(f"command_{type(exc).__name__}") from exc


def _inspect_process(pid: int):
    from core.runtime.role_launcher import inspect_process

    return inspect_process(pid)


def _manager_path(role: str) -> Path:
    return api.MANAGER_DIR / f"{api.LABELS[role]}.plist"


def sentinel_binary_identity(path: Path) -> dict[str, str]:
    """Read a real executable artifact without following a substituted symlink."""
    path = api.Path(path)
    if not path.is_absolute():
        api._fail("sentinel_binary_invalid")
    try:
        before = path.lstat()
        if not api.stat.S_ISREG(before.st_mode) or not api.os.access(path, api.os.X_OK):
            api._fail("sentinel_binary_invalid")
        descriptor = api.os.open(path, api.os.O_RDONLY | getattr(api.os, "O_NOFOLLOW", 0))
        with api.os.fdopen(descriptor, "rb") as stream:
            opened = api.os.fstat(stream.fileno())
            if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
                api._fail("sentinel_binary_changed_concurrently")
            digest = api.hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
            digest = digest.hexdigest()
            after = api.os.fstat(stream.fileno())
        final = path.lstat()
        identity = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_size,
                                  value.st_mtime_ns, value.st_ctime_ns)
        if identity(opened) != identity(after) or identity(after) != identity(final):
            api._fail("sentinel_binary_changed_concurrently")
    except OSError as exc:
        raise api.DeployLocalError("sentinel_binary_invalid") from exc
    return {"path": str(path), "sha256": digest}


def manager_hashes() -> dict[str, str]:
    result = {}
    for role in api.ROLES:
        path = api._manager_path(role)
        if path.is_symlink() or not path.is_file():
            api._fail("manager_file_invalid")
        result[role] = api.hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _atomic_write(path: Path, payload: bytes) -> None:
    if path.is_symlink():
        api._fail("manager_symlink_rejected")
    temporary = path.with_name(f".{path.name}.tmp-{api.uuid.uuid4().hex}")
    try:
        descriptor = api.os.open(temporary, api.os.O_WRONLY | api.os.O_CREAT | api.os.O_EXCL, 0o600)
        with api.os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            api.os.fsync(stream.fileno())
        api.os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _retarget_plist(
    original: dict[str, Any],
    *,
    role: str,
    release: Path,
    interpreter: Path | None = None,
    http_threads: int | None = None,
    sentinel_binary: Path | None = None,
) -> dict[str, Any]:
    """改变包目录、入口脚本及明确传入的本地启动参数。"""
    if role not in api.ROLES:
        api._fail("role_invalid")
    if http_threads is not None and (type(http_threads) is not int or not 1 <= http_threads <= 128):
        api._fail("http_threads_invalid")
    value = api.deepcopy(original)
    arguments = value.get("ProgramArguments")
    working = value.get("WorkingDirectory")
    environment = value.get("EnvironmentVariables")
    if not isinstance(arguments, list) or len(arguments) < 2:
        api._fail("manager_arguments_invalid")
    if not isinstance(working, str) or not api.Path(working).is_absolute():
        api._fail("manager_working_directory_invalid")
    if not isinstance(environment, dict):
        api._fail("manager_environment_invalid")
    entrypoint = f"{role}.py"
    old_entrypoint = str(api.Path(working).resolve() / entrypoint)
    if str(arguments[1]) != old_entrypoint:
        api._fail("manager_entrypoint_invalid")
    if interpreter is not None:
        interpreter = api.Path(interpreter)
        if not interpreter.is_absolute():
            api._fail("interpreter_invalid")
        arguments[0] = str(interpreter)
    if sentinel_binary is not None:
        if not api.Path(sentinel_binary).is_absolute():
            api._fail("sentinel_binary_invalid")
        environment["SENTINEL_RS_BIN"] = str(sentinel_binary)
        environment["TURB_SENTINEL_RS_BIN"] = str(sentinel_binary)
    arguments[1] = str(release / entrypoint)
    if role == "web" and http_threads is not None:
        if "--http-threads" in arguments:
            index = arguments.index("--http-threads") + 1
            if index >= len(arguments):
                api._fail("manager_arguments_invalid")
            arguments[index] = str(http_threads)
        else:
            arguments += ["--http-threads", str(http_threads)]
    value["ProgramArguments"] = arguments
    value["WorkingDirectory"] = str(release)
    value["EnvironmentVariables"] = environment
    return value
