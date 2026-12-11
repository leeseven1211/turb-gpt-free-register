"""
config 包的统一入口。

为保留 `from config import USER_AGENT` 这种历史用法，本文件把所有子模块的常量
重新导出到包顶层。新代码推荐按子模块直接导入：
    from config.email import EMAIL_SOURCE
    from config.proxy import pick_proxy

子模块清单：
    config.browser           浏览器指纹 / wreq impersonate / HTTP 超时
    config.openai_protocol   OpenAI OAuth 固定参数 / Sentinel 版本
    config.proxy             代理池 + 随机抽取
    config.register          注册默认信息（邮箱、密码、名称、生日）
    config.email             Outlook 邮箱账号池 + OTP 轮询
    config.twofa             2FA 开关
"""

from config.env_loader import load_env
load_env(override=False)

from config._legacy_exports import legacy_export_values as _legacy_export_values

globals().update(_legacy_export_values())

# ---------- 热加载支持 ----------
# WebUI 改配置后调 reload_all() 会校验并尝试让所有运行时代码看到新值，无需
# 重启进程。reload_all 的模块回滚只保证失败后恢复 writer 状态；它不把旧式
# `mod.CONSTANT` 读者变成全局无锁原子读者。旧代码若需要一致版本，应在一次
# 业务操作开始时调用 `config.non_sensitive_snapshot()`，并只使用该对象的
# values；`from config import CONSTANT` / `from config.module import CONSTANT`
# 的迁移边界仍由调用方自行处理。
import importlib as _importlib
import os as _os
import sys as _sys
import threading as _threading
from contextlib import contextmanager as _contextmanager
from contextvars import ContextVar as _ContextVar

_RELOADABLE_SUBMODULES = (
    "config.concurrency",
    "config.browser",
    "config.openai_protocol",
    "config.proxy",
    "config.register",
    "config.account",
    "config.email",
    "config.twofa",
    "config.roxybrowser",
    "config.flow_trigger",
    "config.codex",
    "config.sub2api",
    "config.c2a",
    "config.humanize",
    "config.registration_debug",
    "config.operations",
    "config.sales",
    "config.sentinel_rs",
)

_RELOAD_LOCK = _threading.RLock()
_DEFERRED_PUBLICATION = _ContextVar("runtime_config_deferred_publication", default=None)
_APPLIED_DB_REVISION = None  # DB counter; independent of ConfigSnapshot.revision.



@_contextmanager
def deferred_publication():
    """数据库事务提交前不向任务读者发布候选快照。"""
    global _APPLIED_DB_REVISION
    existing = _DEFERRED_PUBLICATION.get()
    if existing is not None:
        yield existing
        return
    holder = {}
    token = _DEFERRED_PUBLICATION.set(holder)
    try:
        yield holder
        if "candidate" in holder:
            from config.schema import publish_config_snapshot
            guard = holder.get("before_publish")
            if guard is None:
                holder["published"] = publish_config_snapshot(holder["candidate"])
            else:
                holder["published"] = publish_config_snapshot(holder["candidate"], before_publish=guard)
            _APPLIED_DB_REVISION = holder.get("db_revision")
    finally:
        _DEFERRED_PUBLICATION.reset(token)


def capture_reload_state():
    """保存配置兼容层和已发布快照，供数据库提交失败时恢复。"""
    from config import schema, runtime
    snapshot = schema.non_sensitive_snapshot()
    modules = {name: _sys.modules.get(name) for name in _RELOADABLE_SUBMODULES}
    return {
        "package": dict(globals()), "modules": modules,
        "namespaces": {name: dict(module.__dict__) for name, module in modules.items() if module is not None},
        "snapshot": snapshot, "runtime": runtime.capture_state(),
    }


def restore_reload_state(state) -> None:
    """恢复精确对象，不重新读取已回滚的候选配置。"""
    from config import schema, runtime
    for name, module in state["modules"].items():
        if module is None:
            _sys.modules.pop(name, None)
        else:
            _sys.modules[name] = module
            module.__dict__.clear()
            module.__dict__.update(state["namespaces"][name])
    with schema._SNAPSHOT_LOCK:
        schema._PUBLISHED_SNAPSHOT = state["snapshot"]
    runtime.restore_state(state["runtime"])
    for key in set(globals()) - state["package"].keys():
        globals().pop(key, None)
    globals().update(state["package"])


def reload_all() -> list[str]:
    """
    带候选快照发布和失败回滚的热重载，返回成功 reload 的模块名列表。

    先保存所有参与模块的 namespace、config 包顶层导出和进程环境；任一
    子模块或顶层同步失败时全部恢复。新 snapshot 读者只会看到旧版或新版；
    旧式直接读取模块常量的读者仍受逐模块 reload 迁移边界约束。
    """
    global _APPLIED_DB_REVISION
    with _RELOAD_LOCK:
        # 先确保已有稳定旧版本；这样并发读者不会在本次候选 reload 期间
        # 首次初始化并发布一份可能需要回滚的环境快照。
        from config.schema import non_sensitive_snapshot

        non_sensitive_snapshot()
        package_before = dict(globals())
        environment_before = dict(_os.environ)
        environment_expected = dict(_os.environ)
        module_before = {
            name: _sys.modules.get(name)
            for name in _RELOADABLE_SUBMODULES
        }
        namespace_before = {
            name: dict(module.__dict__)
            for name, module in module_before.items()
            if module is not None
        }
        reloaded = []
        try:
            from config.env_loader import load_env
            from config.schema import build_non_sensitive_snapshot, publish_config_snapshot

            load_env(override=True)
            environment_expected = dict(_os.environ)
            # 先离线解析/严格校验整套候选配置并构建稳定快照；模块 reload
            # 失败时这个候选尚未发布。
            candidate_snapshot = build_non_sensitive_snapshot(strict=True)
            for name in _RELOADABLE_SUBMODULES:
                mod = _sys.modules.get(name)
                if mod is None:
                    mod = _importlib.import_module(name)
                else:
                    _importlib.reload(mod)
                reloaded.append(name)
            # 同步刷新 config 包顶层的"被绑死"常量。
            _refresh_top_level_constants()
            # 仅在所有兼容模块成功后做一次 snapshot reference swap。
            deferred = _DEFERRED_PUBLICATION.get()
            if deferred is None:
                publish_config_snapshot(candidate_snapshot)
                _APPLIED_DB_REVISION = None
            else:
                deferred["candidate"] = candidate_snapshot
            return reloaded
        except Exception:
            # 恢复模块字典和 sys.modules 中的精确对象。仅处理本次 reload
            # 清单内的模块，不触碰其他业务模块或运行时数据。
            for name, module in module_before.items():
                if module is None:
                    _sys.modules.pop(name, None)
                    continue
                _sys.modules[name] = module
                previous_namespace = namespace_before[name]
                module.__dict__.clear()
                module.__dict__.update(previous_namespace)

            from config.env_loader import restore_environment

            restore_environment(environment_before, environment_expected)

            # 恢复 config 包所有原有属性，去掉失败过程中新增的模块/常量。
            current_keys = set(globals())
            for key in current_keys - set(package_before):
                globals().pop(key, None)
            globals().update(package_before)
            raise


def apply_runtime_snapshot(values: dict[str, str], db_revision: int, *, before_publish=None) -> tuple[int, int]:
    """Strictly apply one committed DB image; return DB and local revisions.

    Never opens a DB transaction or reloads bootstrap. The observer's deadline
    fence runs while the old immutable snapshot is still published. A failed
    validation/reload/fence/publisher restores modules, env, facade and snapshot.
    """
    from config import runtime, schema
    from config.env_loader import restore_environment

    if isinstance(db_revision, bool) or not isinstance(db_revision, int) or db_revision < 0:
        raise ValueError("runtime_config_invalid_revision")
    with _RELOAD_LOCK:
        if _DEFERRED_PUBLICATION.get() is not None:
            raise RuntimeError("runtime_config_nested_publication")
        if _APPLIED_DB_REVISION is not None and _APPLIED_DB_REVISION >= db_revision:
            # Web save may have committed a newer image while observer was
            # reading. Never overwrite it with a stale candidate.
            if before_publish is not None:
                before_publish()
            return _APPLIED_DB_REVISION, schema.non_sensitive_snapshot().revision
        # Freeze the old snapshot before any candidate projection, including
        # the very first observer application in this process.
        schema.non_sensitive_snapshot()
        with runtime.pinned_values(values):
            saved = capture_reload_state()
            environment_before = dict(_os.environ)
            try:
                with deferred_publication() as publication:
                    reload_all()
                    publication["db_revision"] = db_revision
                    publication["before_publish"] = before_publish
                    if before_publish is not None:
                        before_publish()
            except BaseException:
                restore_environment(environment_before, dict(_os.environ))
                restore_reload_state(saved)
                raise
            # Invalidate facade cache only after successful publication. Future
            # readers may observe newer persisted data, never an old cache image.
            runtime.reset_cache()
            return db_revision, schema.non_sensitive_snapshot().revision


def _refresh_top_level_constants() -> None:
    """把刚 reload 的子模块的常量重新拷一份到 config 包顶层。"""
    import config as _self
    # 由同一 reload 清单驱动，避免新增 schema 模块只 reload 了模块对象，
    # 却遗漏 config 包顶层仍被旧调用方读取的兼容常量。
    sources = [
        _sys.modules.get(name) or _importlib.import_module(name)
        for name in _RELOADABLE_SUBMODULES
    ]
    for src in sources:
        for k in dir(src):
            if k.isupper() or k in ("pick_proxy", "pick_browser_profile", "build_browser_environment", "validate_browser_profile"):
                setattr(_self, k, getattr(src, k))


# 新任务/服务代码的稳定入口。返回的 ConfigSnapshot 在进程内不可变，且不含
# secret 字段；不要把旧式逐项常量读取误当作 snapshot 事务。
from config.schema import (
    ConfigSnapshot,
    build_non_sensitive_snapshot,
    get_non_sensitive_snapshot,
    non_sensitive_snapshot,
)

from config._public_names import PUBLIC_NAMES as _PUBLIC_NAMES

__all__ = list(_PUBLIC_NAMES)
