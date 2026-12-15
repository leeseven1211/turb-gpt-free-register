"""按路径和内容复用环境键名。缓存异常时仍由原扫描器决定隔离范围。"""
from __future__ import annotations

from contextlib import contextmanager, ExitStack, suppress
import hashlib
import json
import marshal
import os
from pathlib import Path
import stat
import sys
from uuid import uuid4

from tools import isolated_env_keys as keys


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# 同时绑定进程实际加载的提取器，避免已启动的旧进程给新规则发布旧结果。
# 仅对本地代码对象求摘要，从不反序列化缓存中的代码。
_LOADED_RULES = _digest(b"".join(
    marshal.dumps(fn.__code__, 2)
    for fn in (keys._constant_string, keys._attribute_path, keys._assigned_env_key_names,
               keys._extract_keys, keys._python_files)
))


def _version() -> str:
    settings = [
        sorted(keys._ENV_HELPERS), sorted(keys._ENV_METHODS),
        sorted(keys._SCHEMA_KEY_MAPPINGS), keys._SAFE_IDENTIFIER.pattern,
    ]
    rules = Path(keys.__file__).read_bytes() + json.dumps(settings).encode()
    return f"2:{sys.version_info.major}.{sys.version_info.minor}:{_LOADED_RULES}:{_digest(rules)}"


def _check_owner(fd: int, *, private: bool) -> os.stat_result:
    info = os.fstat(fd)
    if info.st_uid != os.getuid() or info.st_mode & (0o077 if private else 0o022):
        raise PermissionError("缓存路径权限不安全")
    return info


@contextmanager
def _directory():
    """逐层打开目录，后续操作只使用已校验的目录描述符。"""
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise OSError("当前平台不支持安全的缓存目录")
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    with ExitStack() as stack:
        fd = os.open(Path.home(), flags)
        stack.callback(os.close, fd)
        _check_owner(fd, private=False)
        for name in (".cache", "turb-validation"):
            with suppress(FileExistsError):
                os.mkdir(name, mode=0o700, dir_fd=fd)
            fd = os.open(name, flags, dir_fd=fd)
            stack.callback(os.close, fd)
            _check_owner(fd, private=name == "turb-validation")
        yield fd


def _encode(data: dict) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def _load(directory: int, name: str, version: str) -> dict:
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    except FileNotFoundError:
        return {}
    try:
        info = _check_owner(fd, private=True)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 16 * 1024 * 1024:
            raise PermissionError("不可信的缓存文件")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = json.load(stream)
    finally:
        os.close(fd)
    if not isinstance(data, dict) or data.get("version") != version:
        return {}
    checksum = data.pop("checksum", None)
    if _digest(_encode(data)) != checksum or not isinstance(data.get("files"), dict):
        return {}
    return data["files"]


def _save(directory: int, name: str, version: str, files: dict) -> None:
    data = dict(version=version, files=files)
    data["checksum"] = _digest(_encode(data))
    temporary = f".{uuid4().hex}.tmp"
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(_encode(data))
        os.replace(temporary, name, src_dir_fd=directory, dst_dir_fd=directory)
    finally:
        with suppress(FileNotFoundError):
            os.unlink(temporary, dir_fd=directory)


def _matching(entry, digest: str) -> bool:
    return (
        isinstance(entry, list) and len(entry) == 2 and entry[0] == digest
        and isinstance(entry[1], list)
        and all(isinstance(k, str) and keys._SAFE_IDENTIFIER.fullmatch(k) for k in entry[1])
    )


def _indexed(root: Path, reference: set[str] | None = None) -> set[str]:
    version = _version()
    name = _digest(os.fsencode(root)) + ".json"
    with _directory() as directory:
        try:
            old = _load(directory, name, version)
        except (ValueError, RecursionError):
            old = {}
        current = {}
        result = set(keys._PROCESS_ENV_KEYS)
        paths = keys._python_files(root)
        for path in paths:
            raw = path.read_bytes()
            relative = path.relative_to(root).as_posix()
            digest = _digest(raw)
            entry = old.get(relative)
            if not _matching(entry, digest):
                entry = [digest, sorted(keys._extract_keys(path, raw.decode("utf-8")))]
            current[relative] = entry
            result.update(entry[1])

        # 缓存命中也核对内容。扫描中若发生编辑，放弃本次索引并重新全扫。
        if paths != keys._python_files(root) or _version() != version:
            raise OSError("扫描期间源码清单或规则发生变化")
        for path in paths:
            if _digest(path.read_bytes()) != current[path.relative_to(root).as_posix()][0]:
                raise OSError("扫描期间文件发生变化")
        if reference is not None and result != reference:
            # 比对失败的候选不可发布，已有索引也不能继续命中。
            _save(directory, name, version, {})
        elif current != old:
            _save(directory, name, version, current)
        return result


def scan_keys(root: Path, mode: str) -> set[str]:
    if mode == "off":
        return keys.collect_application_env_keys(root)
    if mode not in {"compare", "use"}:
        raise ValueError("未知环境键索引模式")
    original = keys.collect_application_env_keys(root) if mode == "compare" else None
    try:
        indexed = _indexed(root.resolve(), original)
    except (OSError, UnicodeError, RuntimeError) as exc:
        if isinstance(exc, keys.TestEnvironmentError):
            raise
        print("环境键索引不可用，执行完整扫描", file=sys.stderr)
        return keys.collect_application_env_keys(root)
    if original is None:
        return indexed
    verdict = "一致" if original == indexed else "不一致，使用完整扫描结果"
    print(f"环境键索引比对{verdict}", file=sys.stderr)
    return original
