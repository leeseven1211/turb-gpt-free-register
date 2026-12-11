"""WebUI 配置编辑入口。

可编辑字段及生效配置由 config.schema 管理。启动值写入项目根目录的
.env，运行配置由 config.runtime 保存。
"""
import logging
import os
import threading
from pathlib import Path

from config.schema import (
    CONFIG_SCHEMA,
    ConfigValidationError,
    build_non_sensitive_snapshot,
    config_revision,
    effective_config_metadata,
    non_sensitive_snapshot,
    resolve_field,
    validate_config_updates,
)

from webui.config_editor_values import (
    _PLACEHOLDER_EMPTY as _PLACEHOLDER_EMPTY,
    _coerce_raw_value as _coerce_raw_value,
    _find_assignment_value_node as _find_assignment_value_node,
    _format_env_value as _format_env_value,
    _literal_default_from_expr as _literal_default_from_expr,
    _normalize_config_value as _normalize_config_value,
    _parse_env_typed_value as _parse_env_typed_value,
    _parse_value_from_source as _parse_value_from_source,
)
from webui.presentation.config_fields import (
    _HIDDEN_MAIL_ADAPTER_KEYS as _HIDDEN_MAIL_ADAPTER_KEYS,
    _HIDDEN_MAIL_ADAPTER_PREFIXES as _HIDDEN_MAIL_ADAPTER_PREFIXES,
    _deployment_metadata as _deployment_metadata,
    project_config_fields,
)


_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_CONFIG_DIR = _PROJECT_ROOT / "config"
EXPLICIT_EMPTY_LIST_KEYS = {"PROXY_POOL"}

EDITABLE_FIELDS = CONFIG_SCHEMA.editor_metadata()
_FIELD_BY_KEY = {f["key"]: f for f in EDITABLE_FIELDS}

# 固定大小的线程池和 Flask 鉴权上下文在启动时读取这些设置。
RESTART_REQUIRED_KEYS = CONFIG_SCHEMA.restart_keys()


# 旧配置路径调用仍从此模块读取项目根目录。

def _config_path(filename: str) -> Path:
    path = (_CONFIG_DIR / filename).resolve()
    # 防目录穿越：必须落在 config/ 下
    if _CONFIG_DIR not in path.parents:
        raise ValueError(f"非法配置路径: {filename}")
    return path


def get_config() -> list[dict]:
    """返回所有可编辑项的当前值 + 元信息，供前端渲染表单。

    有效值和来源统一由 ``config.schema`` 解析。secret 字段只返回是否已配置，
    不返回明文。
    """
    from config.env_loader import load_env

    load_env(override=True)
    return project_config_fields(effective_config_metadata())


def get_concurrency_migration_preview() -> dict:
    """读取权威配置后生成迁移建议，响应仅包含并发字段。"""
    from config import runtime
    from config.concurrency import migration_preview

    return migration_preview(runtime.load_values(force=True))


def get_config_snapshot():
    """返回供后续任务绑定的不可变、非敏感配置快照。"""
    return non_sensitive_snapshot()


_CONFIG_WRITE_LOCK = threading.RLock()
_REGISTRATION_COUNTRY_MIGRATION_KEYS = frozenset({
    "PROXY_POOL_DEFAULT_COUNTRY", "PROXY_1024_REGION", "PROXY_1024_API_URL",
})


def update_config(updates: dict) -> dict:
    """严格校验并原子保存一批 WebUI 配置。

    候选值通过 schema 后才保存；写库、热加载或事务提交失败均恢复原状态。
    """
    if not updates:
        local_snapshot_revision = config_revision()
        return {
            "updated": [],
            "ignored": [],
            "env_updated": [],
            "database_updated": [],
            "reloaded": False,
            "reload_modules": [],
            "restart_required": [],
            "config_revision": local_snapshot_revision,
            "local_snapshot_revision": local_snapshot_revision,
            "persisted_db_revision": None,
            "web_reloaded": False,
            "worker_application": {"state": "unknown", "applied_db_revision": None},
        }

    from config.env_loader import env_file_lock, env_path, load_env, restore_environment
    from config import runtime
    import config as config_package

    path = env_path()
    with _CONFIG_WRITE_LOCK, env_file_lock(), config_package._RELOAD_LOCK:
        # 保存前固定已发布的旧版本；reload 成功前不会替换它，失败时任务
        # 读者仍能继续使用同一个 snapshot 对象。
        non_sensitive_snapshot()
        old_configuration = config_package.capture_reload_state()
        old_exists = path.exists()
        old_bytes = path.read_bytes() if old_exists else None
        old_environment = dict(os.environ)
        environment_expected = dict(os.environ)
        persisted_db_revision = None
        try:
            # 在写 `.env` 前严格校验整套候选环境；候选 snapshot 仍未发布。
            # load_env 遵守 PYTHON_DOTENV_DISABLED，隔离测试不会被工作区 dotenv 污染。
            load_env(override=True)
            environment_expected = dict(os.environ)
            with config_package.deferred_publication() as publication, runtime.persistence_transaction() as persistence_conn:
                # 等待跨进程配置锁期间可能有其他进程提交，校验必须使用锁内最新值。
                load_env(override=True)
                environment_expected = dict(os.environ)
                normalized = validate_config_updates(updates)
                from config.concurrency import POLICY_KEYS, WORKER_KEYS
                if set(normalized).intersection(POLICY_KEYS):
                    current_values = runtime.load_values(force=True)
                    if current_values is not None and "CONCURRENCY_POLICY_REVISION" not in current_values:
                        missing = [key for key in POLICY_KEYS if key not in normalized]
                        if missing:
                            raise ConfigValidationError({
                                ("GLOBAL_TASK_WORKERS" if key == "CONCURRENCY_POLICY_REVISION" else key):
                                    "首次启用请预览并一次保存完整并发策略；草稿已保留。" for key in missing
                            }, code="concurrency_policy_migration_required")
                if "REGISTRATION_COUNTRY" not in normalized and _REGISTRATION_COUNTRY_MIGRATION_KEYS.intersection(normalized):
                    current_country = resolve_field(CONFIG_SCHEMA["REGISTRATION_COUNTRY"], os.environ)
                    if current_country.source_key != "REGISTRATION_COUNTRY":
                        normalized["REGISTRATION_COUNTRY"] = current_country.value
                persisted_updates = {
                    key: _format_env_value(value, _FIELD_BY_KEY[key]["type"])
                    for key, value in normalized.items()
                }
                candidate_environment = dict(os.environ)
                candidate_environment.update(persisted_updates)
                candidate = build_non_sensitive_snapshot(candidate_environment, strict=True)
                from config.deployment import browser_config_update_errors
                deployment_errors = browser_config_update_errors(normalized, candidate.values)
                if deployment_errors:
                    raise ConfigValidationError(deployment_errors)
                database_active = runtime.database_enabled()
                written = runtime.write_persisted_values(persisted_updates)
                env_updated = [key for key in written if runtime.is_bootstrap_key(key) or not database_active]
                database_updated = [key for key in written if not runtime.is_bootstrap_key(key) and database_active]
                environment_expected = dict(os.environ)
                reload_modules = config_package.reload_all()
                environment_expected = dict(os.environ)
                if database_active:
                    # Read the receipt inside this writer transaction. A later
                    # writer must not change which revision this save reports.
                    persisted_db_revision = runtime._repository().current_revision(conn=persistence_conn)
                    publication["db_revision"] = persisted_db_revision
        except BaseException:
            # 恢复精确的单个 .env 文件；不会触碰其他目录或运行时数据。
            if old_exists:
                path.write_bytes(old_bytes or b"")
            elif path.exists():
                path.unlink()
            restore_environment(old_environment, environment_expected)
            config_package.restore_reload_state(old_configuration)
            raise
        # Bind this receipt to its own publication. A subsequent save or an
        # observer publication must not replace the revision reported here.
        local_snapshot_revision = publication.get("published", old_configuration["snapshot"]).revision

    updated = list(normalized)
    if set(updated).intersection(WORKER_KEYS):
        try:
            from core.operations.task_gateway import notify_dispatch
            notify_dispatch()
        except Exception:
            logging.getLogger(__name__).exception("并发配置已保存，调度唤醒失败，等待下次轮询更新")
    return {
        "updated": updated,
        "ignored": [],
        "env_updated": env_updated,
        "database_updated": database_updated,
        "reloaded": True,
        "reload_modules": reload_modules,
        "restart_required": [key for key in updated if key in RESTART_REQUIRED_KEYS],
        "config_revision": local_snapshot_revision,
        "local_snapshot_revision": local_snapshot_revision,
        "persisted_db_revision": persisted_db_revision,
        "web_reloaded": True,
        # T7 supplies fresh Worker status separately. Local publication is not
        # evidence that another process has observed this DB revision.
        "worker_application": {"state": "unknown", "applied_db_revision": None},
    }
