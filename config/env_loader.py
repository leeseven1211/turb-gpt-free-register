# -*- coding: utf-8 -*-
"""加载启动配置与数据库运行配置，并提供物理 .env 文件操作。

设计目标：
  - 重要 API Key 不进 git 跟踪的 config/*.py 默认值
  - config 模块启动 / reload 时投影数据库运行配置
  - WebUI 仅将启动字段写入 .env，运行字段由配置门面分流
"""
from __future__ import annotations

import os
import threading
from contextlib import contextmanager
from pathlib import Path

from config import env_file
from config.env_file import _escape_env_value as _escape_env_value
from config.env_values import (
    EXPLICIT_EMPTY_LIST_ENV_KEYS as EXPLICIT_EMPTY_LIST_ENV_KEYS,
)
from config.env_values import (
    SECRET_ENV_KEYS as SECRET_ENV_KEYS,
)
from config.env_values import (
    _coerce_env_value as _coerce_env_value,
)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ENV_PATH = _PROJECT_ROOT / ".env"
_LOADED = False
_MISSING = object()
_ENV_WRITE_LOCK = threading.RLock()
_ENV_WRITE_DEPTH = threading.local()

def env_path() -> Path:
    """外置 bootstrap 只认显式绝对路径，锁内始终使用同一文件。"""
    locked_path = getattr(_ENV_WRITE_DEPTH, "path", None)
    if locked_path is not None:
        return locked_path
    raw = str(os.environ.get("TURB_BOOTSTRAP_ENV_FILE") or "").strip()
    if not raw:
        return _ENV_PATH
    path = Path(raw)
    if not path.is_absolute():
        raise ValueError("bootstrap_env_file_absolute_required")
    path = path.resolve()
    if not path.is_file():
        raise ValueError("bootstrap_env_file_missing")
    try:
        with path.open("rb"):
            pass
    except OSError:
        raise ValueError("bootstrap_env_file_unreadable") from None
    return path


def dotenv_loading_disabled() -> bool:
    """返回是否显式禁止 dotenv/内置 parser 读取项目 ``.env``。"""
    return str(os.getenv("PYTHON_DOTENV_DISABLED", "")).strip().lower() in {
        "1", "true", "yes", "on", "y",
    }


def load_env(*, override: bool = False) -> Path:
    """先加载 bootstrap，再延迟读取数据库；激活后不加载文件运行值。"""
    global _LOADED
    path = env_path()
    from config import runtime
    if runtime.has_pinned_values():
        # Observer reload must preserve the process's startup identity and key.
        runtime.load_values(force=True)
        return path
    # 测试 launcher 会显式设置此标志，必须在 python-dotenv 导入和内置
    # parser 分支之前短路，确保任何依赖版本下都不会读入工作区 .env。
    if dotenv_loading_disabled():
        _LOADED = True
        runtime.load_values(force=override)
        return path

    # 连接数据库前仅准备启动身份，防止旧运行文件进入激活后的进程环境。
    for key, value in read_env_file(override=override).items():
        if runtime.is_bootstrap_key(key) and (override or key not in os.environ):
            os.environ[key] = value
    _LOADED = True  # 仓库连接会调用 ensure_loaded，避免递归初始化。
    try:
        if runtime.load_values(force=override) is not None:
            return path
    except BaseException:
        _LOADED = False
        raise

    try:
        from dotenv import load_dotenv
    except ImportError:  # pragma: no cover
        if path.exists():
            for key, value in read_env_file().items():
                if override or key not in os.environ:
                    os.environ[key] = value
        _LOADED = True
        return path

    if path.exists():
        load_dotenv(dotenv_path=path, override=override)
    else:
        # 仍然允许系统环境变量生效
        load_dotenv(override=override)
    _LOADED = True
    return path


def ensure_loaded() -> None:
    if not _LOADED:
        load_env(override=False)


def env_str(key: str, default: str = "") -> str:
    ensure_loaded()
    value = os.getenv(key)
    if value is None or str(value).strip() == "":
        return default
    return str(value).strip()


def read_env_file(*, override: bool = False) -> dict[str, str]:
    """使用与 load_dotenv 相同的引号、插值和注释规则解析物理文件。"""
    return env_file.read_values(env_path(), override=override)


def restore_environment(before: dict[str, str], expected: dict[str, str] | None = None) -> None:
    """有条件地恢复本次配置操作触碰的环境键。

    ``expected`` 是本次操作完成后观察到的环境；当前值若已被别的线程改写，
    则跳过该键，避免用 ``clear()`` 覆盖不相干的并发环境变更。
    """
    observed = dict(os.environ) if expected is None else expected
    keys = set(before) | set(observed)
    for key in keys:
        current = os.environ.get(key, _MISSING)
        expected_value = observed.get(key, _MISSING)
        if current != expected_value:
            continue
        previous = before.get(key, _MISSING)
        if previous is _MISSING:
            os.environ.pop(key, None)
        else:
            os.environ[key] = previous


@contextmanager
def env_file_lock():
    """配置保存与收件密钥快照共享可重入的跨进程文件写锁。"""
    with _ENV_WRITE_LOCK:
        depth = getattr(_ENV_WRITE_DEPTH, "value", 0)
        if depth:
            _ENV_WRITE_DEPTH.value = depth + 1
            try:
                yield
            finally:
                _ENV_WRITE_DEPTH.value = depth
            return
        path = env_path()
        lock_path = path.with_name(path.name + ".lock")
        descriptor = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                import fcntl
            except ImportError:  # Windows 仍由进程内锁保护现有单进程配置入口。
                fcntl = None
            if fcntl is not None:
                fcntl.flock(descriptor, fcntl.LOCK_EX)
            _ENV_WRITE_DEPTH.path = path
            _ENV_WRITE_DEPTH.value = 1
            try:
                yield
            finally:
                _ENV_WRITE_DEPTH.value = 0
                _ENV_WRITE_DEPTH.path = None
                if fcntl is not None:
                    fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)


def write_env_values(updates: dict[str, str]) -> list[str]:
    """与 WebUI 回滚事务共同保护密钥版本，避免并发写入丢失。"""
    if not updates:
        return []
    with env_file_lock():
        return _write_env_values_locked(updates)


def _write_env_values_locked(updates: dict[str, str]) -> list[str]:
    """更新 .env 中的若干 key；不存在则追加。返回实际写入的 key 列表。"""
    if not updates:
        return []

    written = env_file.write_values(env_path(), updates)

    # 让当前进程立刻看到新值
    load_env(override=True)
    if dotenv_loading_disabled():
        # 测试/受控运行器明确禁止 dotenv 读取；这里的值来自本次显式
        # 调用者，而不是文件，因此可以安全地进入当前进程并参与 reload。
        # 不调用 read_env_file，避免把工作区 .env 带入隔离环境。
        for key, value in updates.items():
            os.environ[str(key)] = "" if value is None else str(value)
    return written


def env_value(key: str, default=None, vtype: str | None = None):
    ensure_loaded()
    raw = os.getenv(key)
    # `.env.example` 和 WebUI 里常见 `KEY=` / `KEY=""` 这种空配置。
    # 空值表示“未配置，使用 config/*.py 里的默认值”，否则 bool 默认 True
    # 会被空字符串误覆盖成 False，str/list 默认值也会被误清空。
    if raw is None:
        return default
    if str(raw).strip() == "":
        if vtype == "list_str_multiline" and key in EXPLICIT_EMPTY_LIST_ENV_KEYS:
            return []
        return default
    try:
        return _coerce_env_value(raw, default, vtype)
    except Exception:
        return default


def env_bool(key: str, default: bool = False) -> bool:
    return bool(env_value(key, default, "bool"))


def env_int(key: str, default: int = 0) -> int:
    return int(env_value(key, default, "int"))


def env_float(key: str, default: float = 0.0) -> float:
    return float(env_value(key, default, "float"))


def env_list(key: str, default: list[str] | None = None) -> list[str]:
    return list(env_value(key, default or [], "list_str_multiline"))


def apply_env_overrides(namespace: dict, schema: dict[str, str] | None = None) -> None:
    """用统一 schema 覆盖模块 globals() 中的配置常量。

    ``schema`` 参数保留给测试和旧外部调用方；项目内配置模块不再各自维护
    override mapping，而是由 ``config.schema`` 根据模块名集中解析。坏值仍按
    历史行为回退默认值，WebUI 保存入口则使用严格校验。
    """
    from config.schema import apply_env_namespace

    apply_env_namespace(namespace, schema)
