# -*- coding: utf-8 -*-
"""运行配置持久化门面；启动参数留在文件，激活后数据库拥有运行值。"""
from __future__ import annotations

import os
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar

BOOTSTRAP_KEYS = frozenset({
    "DATABASE_URL", "TURB_ALLOW_PRODUCTION_DB", "WEBUI_AUTH_CODE", "WEBUI_SESSION_SECRET",
    "TURB_MAIL_CONSUMER_ID", "TURB_DB_SCHEMA", "TURB_DB_POOL_MAX", "TURB_CONFIG_ENCRYPTION_KEY",
    "C2A_API_KEY", "SALES_LIANDONG_TOKEN",
    "TURB_RUNTIME_MODE", "TURB_INSTANCE_ID", "TURB_RUNTIME_DIR", "TURB_BOOTSTRAP_ENV_FILE",
    "TASK_RUN_LOG_ROOT", "TURB_LEGACY_LOG_ROOTS", "NODE_EXECUTABLE", "OPENAI_SENTINEL_NODE_PATH",
    "ACCOUNT_TASK_DB_SCHEMA", "OPERATION_TASK_DB_SCHEMA", "AUTH_CODE", "WEB_AUTH_CODE",
    "FLASK_SECRET_KEY", "PYTHON_DOTENV_DISABLED", "HOST", "PORT", "OPEN_BROWSER", "VERBOSE",
    "EXTRA_ARGS", "STARTUP_CHECK_TIMEOUT", "PATH", "TMPDIR", "TEMP", "TMP", "TURB_BROWSER_ENABLED",
    "TURB_SENTINEL_RS_BIN", "TURB_SENTINEL_RS_REFRESH_BIN",
})
RETIRED_RUNTIME_ENV_KEYS = (
    "OPENAI_PROTOCOL_VERSION", "ACCOUNT_TOKEN_REFRESH_DRIVER", "ACCOUNT_AUTH_V2_ENABLED",
)
RETIRED_RUNTIME_KEYS = frozenset(RETIRED_RUNTIME_ENV_KEYS)
_LOCK = threading.RLock()
_CACHE_KEY = None
_CACHE_VALUES: dict[str, str] | None = None
_CACHE_AT = 0.0
_PROJECTED_KEYS: set[str] = set()
_IN_TRANSACTION = ContextVar("runtime_config_facade_transaction", default=False)
_PINNED_VALUES = ContextVar("runtime_config_pinned_values", default=None)


def has_pinned_values() -> bool:
    return _PINNED_VALUES.get() is not None


@contextmanager
def pinned_values(values):
    """Reload one committed DB image without rereading DB or bootstrap files.

    Caller holds config._RELOAD_LOCK before this facade lock, matching the Web
    save order. No candidate values enter the shared cache before publication.
    """
    if not isinstance(values, dict) or any(
        not isinstance(key, str) or not isinstance(value, str)
        for key, value in values.items()
    ):
        raise ValueError("runtime_config_invalid_values")
    if any(is_bootstrap_key(key) for key in values):
        raise ValueError("runtime_config_bootstrap_forbidden")
    with _LOCK:
        token = _PINNED_VALUES.set(dict(values))
        try:
            yield
        finally:
            _PINNED_VALUES.reset(token)



def is_bootstrap_key(key: str) -> bool:
    return str(key) in BOOTSTRAP_KEYS


def is_retired_runtime_key(key: str) -> bool:
    """退役选择器不再投影或重新写入；原数据库审计由迁移命令保留。"""
    return str(key) in RETIRED_RUNTIME_KEYS


def _runtime_values(values):
    return {str(key): str(value) for key, value in values.items()
            if not is_bootstrap_key(key) and not is_retired_runtime_key(key)}


def _repository():
    # dotenv 的 bootstrap 已加载后才导入，避免 config/core 相互初始化。
    from core.storage import runtime_config as runtime_config_store
    return runtime_config_store


def _automatic_database_allowed() -> bool:
    from config.env_loader import dotenv_loading_disabled
    from core.storage.configuration_identity import configured
    return not dotenv_loading_disabled() and configured()


def reset_cache() -> None:
    """隔离测试或切换数据源时清空缓存，不改进程环境。"""
    global _CACHE_KEY, _CACHE_VALUES, _CACHE_AT
    with _LOCK:
        _CACHE_KEY, _CACHE_VALUES, _CACHE_AT = None, None, 0.0


def _known_runtime_keys() -> set[str]:
    from config.schema import CONFIG_SCHEMA, LEGACY_ENV_OVERRIDE_TYPES
    keys = set(LEGACY_ENV_OVERRIDE_TYPES)
    for field in CONFIG_SCHEMA.fields:
        keys.add(field.key)
        keys.update(field.aliases)
    keys.update(key for key in os.environ if key.startswith("EMAIL_DERIVATION_") and "_SECRET_" in key)
    return {key for key in keys if not is_bootstrap_key(key)}


def _project(values: dict[str, str], *, read_file: bool = True) -> None:
    from config.env_loader import dotenv_loading_disabled, read_env_file
    global _PROJECTED_KEYS
    values = _runtime_values(values)
    stale = _known_runtime_keys() | _PROJECTED_KEYS | RETIRED_RUNTIME_KEYS
    if read_file and not dotenv_loading_disabled():
        stale.update(key for key in read_env_file() if not is_bootstrap_key(key))
    for key in stale - values.keys():
        os.environ.pop(key, None)
    os.environ.update(values)
    _PROJECTED_KEYS = set(values)


def load_values(*, force: bool = False) -> dict[str, str] | None:
    """激活库时投影权威值；未激活返回 None，失败直接抛出。"""
    global _CACHE_KEY, _CACHE_VALUES, _CACHE_AT
    pinned = _PINNED_VALUES.get()
    if pinned is not None:
        with _LOCK:
            _project(pinned, read_file=False)
            return _runtime_values(pinned)
    if not _automatic_database_allowed():
        return None
    from config.env_loader import env_path
    from core.storage.configuration_identity import cache_identity
    key = (cache_identity(), str(env_path()))
    with _LOCK:
        if _IN_TRANSACTION.get():
            # 未提交值只属于当前保存操作，不能放入跨线程共享的读取缓存。
            values = _repository().read_values()
            if values is None:
                raise RuntimeError("运行配置存储失败：config_not_migrated，请先显式执行配置数据库迁移")
            values = _runtime_values(values)
            _project(values)
            return values
        if force or key != _CACHE_KEY or time.monotonic() - _CACHE_AT >= 1.0:
            values = _repository().read_values()
            if values is None and str(os.getenv("TURB_CONFIG_ENCRYPTION_KEY") or "").strip():
                raise RuntimeError("运行配置存储失败：config_not_migrated，请先显式执行配置数据库迁移")
            # 读取失败时不能把旧缓存伪装成成功，也不能降级到文件。
            _CACHE_VALUES = None if values is None else _runtime_values(values)
            _CACHE_KEY, _CACHE_AT = key, time.monotonic()
        if _CACHE_VALUES is not None:
            _project(_CACHE_VALUES)
            return dict(_CACHE_VALUES)
        return None


def database_enabled() -> bool:
    return load_values() is not None


def read_persisted_values() -> dict[str, str]:
    """读取启动文件与权威运行值；激活后不合并历史运行文件。"""
    from config.env_loader import read_env_file
    physical = read_env_file()
    values = load_values()
    if values is None:
        return {key: value for key, value in physical.items() if not is_retired_runtime_key(key)}
    return {**{key: value for key, value in physical.items() if is_bootstrap_key(key)}, **values}


@contextmanager
def persistence_transaction():
    """数据库写和 reload 共享事务；隔离旧测试不自动建立数据库连接。"""
    # 兼容模块仍从全局环境 reload；提交前禁止其他 facade 读者投影旧库值。
    with _LOCK:
        if database_enabled():
            try:
                from core.storage.runtime_config import submission_scope
                with submission_scope() as batch:
                    token = _IN_TRANSACTION.set(True)
                    try:
                        yield batch
                    finally:
                        _IN_TRANSACTION.reset(token)
            finally:
                reset_cache()
        else:
            yield None


def write_persisted_values(updates: dict[str, str]) -> list[str]:
    """分流写入，禁止未迁移时隐式激活部分运行配置。"""
    from config.env_loader import dotenv_loading_disabled, write_env_values
    if not updates:
        return []
    normalized = {str(key): "" if value is None else str(value) for key, value in updates.items()}
    if RETIRED_RUNTIME_KEYS.intersection(normalized):
        raise ValueError("runtime_config_retired_keys")
    bootstrap = {key: value for key, value in normalized.items() if is_bootstrap_key(key)}
    runtime = {key: value for key, value in normalized.items() if not is_bootstrap_key(key)}
    enabled = database_enabled()
    if runtime and not enabled:
        if dotenv_loading_disabled() and not _automatic_database_allowed():
            return write_env_values(normalized)
        raise RuntimeError("运行配置尚未迁移，请先显式执行配置数据库迁移")
    written = []
    if runtime:
        written.extend(_repository().write_values(runtime, source="webui"))
        reset_cache()
        load_values(force=True)
    if bootstrap:
        written.extend(write_env_values(bootstrap))
    return written


def capture_state():
    with _LOCK:
        return (_CACHE_KEY, None if _CACHE_VALUES is None else dict(_CACHE_VALUES),
                _CACHE_AT, set(_PROJECTED_KEYS))


def restore_state(state) -> None:
    global _CACHE_KEY, _CACHE_VALUES, _CACHE_AT, _PROJECTED_KEYS
    with _LOCK:
        _CACHE_KEY, _CACHE_VALUES, _CACHE_AT, _PROJECTED_KEYS = state


def persistence_revision(batch) -> int:
    """通过受限回执能力读取当前保存事务的版本。"""
    from core.storage.runtime_config import revision_receipt
    return revision_receipt(batch)
