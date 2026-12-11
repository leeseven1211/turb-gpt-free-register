"""配置解析、校验和已发布快照的稳定入口。"""
from __future__ import annotations

import copy
import threading
from types import MappingProxyType
from typing import Any, Mapping

from config.operation_drivers import PROTOCOL_VERSION_OPTIONS, operation_driver_options
from config.schema_data.constraints import (
    LEGACY_ENV_OVERRIDE_TYPES, _ALIASES, _DYNAMIC_PATTERNS, _PLACEHOLDER_EMPTY,
    _PROVIDER_PROXY_KEYS, _RESTART_KEYS, _SECRET_KEYS,
)
from config.schema_data.definitions import CONCURRENCY_WORKER_DEFAULTS, _DEFAULTS, _FIELD_DEFINITIONS, _OPTIONS, _RANGES
from config.schema_fields import (
    CONFIG_FIELDS, CONFIG_SCHEMA, DEFAULTS, SCHEMA, ConfigSchema, _build_fields, _legacy_fields, schema_default,
)
from config.schema_metadata import project_config_metadata, render_env_example_section
from config.schema_resolution import (
    _environment_values, _raw_for_field, apply_env_namespace, resolve_field,
)
from config.schema_types import ConfigField, ConfigOption, ConfigResolution, _LOCAL_EMAIL_SOURCE_VALUES, _option, _options
from config.schema_validation import _coerce, _cross_field_errors, _normalize_string, _validate_value


class ConfigValidationError(ValueError):
    """候选配置不符合 schema 时抛出的稳定异常。"""

    def __init__(self, errors: Mapping[str, str] | str, *, code: str = "config_validation_error"):
        if isinstance(errors, str):
            normalized = {"__config__": errors}
        else:
            normalized = {str(key): str(value) for key, value in errors.items()}
        self.errors = MappingProxyType(dict(normalized))
        self.code = code
        message = "; ".join(f"{key}: {value}" for key, value in normalized.items())
        super().__init__(message or "配置校验失败")


def validate_value(key: str, value: Any) -> Any:
    """按 schema 校验并返回用于保存的规范化值。"""
    field = CONFIG_SCHEMA.get(key)
    if field is None:
        raise ConfigValidationError({key: "未定义配置字段"})
    try:
        return _validate_value(field, value, strict=True)
    except ValueError as exc:
        raise ConfigValidationError({key: str(exc)}) from exc


def validate_config_updates(updates: Mapping[str, Any]) -> dict[str, Any]:
    """一次性校验候选配置；任何字段失败都不返回部分结果。"""
    if not isinstance(updates, Mapping) or not updates:
        raise ConfigValidationError("无更新内容")
    if "ACCOUNT_BATCH_WORKERS" in updates:
        raise ConfigValidationError({
            "ACCOUNT_BATCH_WORKERS": "旧账号公共并发已迁移为全局与独立任务类型上限；请在「系统与维护 → 并发控制」预览并保存新策略。",
        }, code="concurrency_config_migrated")
    errors: dict[str, str] = {}
    normalized: dict[str, Any] = {}
    for raw_key, value in updates.items():
        key = str(raw_key)
        field = CONFIG_SCHEMA.get(key)
        if field is None or not field.editable:
            errors[key] = "未定义或不可编辑的配置字段"
            continue
        try:
            normalized[key] = _validate_value(field, value, strict=True)
            if key == "EMAIL_SOURCE" and any(item not in _LOCAL_EMAIL_SOURCE_VALUES for item in normalized[key].split(",") if item):
                raise ValueError("CLI 默认来源仅支持本地邮箱池")
        except ValueError as exc:
            errors[key] = str(exc)

    # 跨字段约束必须针对合并后的候选值判断，支持同一请求同时打开 gate。
    if not errors:
        current = {key: resolution.value for key, resolution in resolve_config().items()}
        current.update(normalized)
        errors.update(_cross_field_errors(current, updated_keys=normalized))

    if errors:
        raise ConfigValidationError(errors)
    return normalized


def resolve_config(
    env_values: Mapping[str, str] | None = None,
    *,
    strict: bool = False,
) -> dict[str, ConfigResolution]:
    """解析运行字段（含只读历史策略）；``strict`` 用于 reload 前的离线候选校验。"""
    values = dict(env_values) if env_values is not None else _environment_values()
    from config import runtime
    database = env_values is None and runtime.database_enabled()

    def resolve(field, *, strict=False):
        resolution = resolve_field(field, values, strict=strict)
        if database and resolution.source == "env" and not runtime.is_bootstrap_key(field.key):
            return ConfigResolution(resolution.value, "database", resolution.source_key,
                                    resolution.configured, resolution.invalid)
        return resolution
    if not strict:
        return {
            field.key: resolve(field)
            for field in CONFIG_SCHEMA.fields
        }

    resolutions: dict[str, ConfigResolution] = {}
    errors: dict[str, str] = {}
    for field in CONFIG_SCHEMA.fields:
        try:
            resolutions[field.key] = resolve(field, strict=True)
        except (TypeError, ValueError) as exc:
            errors[field.key] = str(exc)
    if not errors:
        errors.update(
            _cross_field_errors({key: resolution.value for key, resolution in resolutions.items()})
        )
    if errors:
        raise ConfigValidationError(errors)
    return resolutions


def effective_config() -> dict[str, Any]:
    return {key: resolution.value for key, resolution in resolve_config().items()}


get_effective_config = effective_config


def effective_config_metadata() -> list[dict[str, Any]]:
    """返回 API 字段列表并区分已发布值与尚未 reload 的当前配置。"""
    resolutions = resolve_config()
    published = non_sensitive_snapshot()
    return project_config_metadata(resolutions, published)


class ConfigSnapshot:
    """不可变、无敏感字段的任务配置快照。"""

    __slots__ = ("revision", "values", "sources")

    def __init__(self, values: Mapping[str, Any], sources: Mapping[str, str], revision: int):
        object.__setattr__(self, "revision", int(revision))
        object.__setattr__(self, "values", MappingProxyType({
            key: _freeze(value) for key, value in values.items()
        }))
        object.__setattr__(self, "sources", MappingProxyType(dict(sources)))

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError("ConfigSnapshot 是不可变对象")

    def get(self, key: str, default: Any = None) -> Any:
        return self.values.get(key, default)

    def as_dict(self) -> dict[str, Any]:
        return {key: _thaw(value) for key, value in self.values.items()}

    def __getitem__(self, key: str) -> Any:
        return self.values[key]

    def __iter__(self):
        return iter(self.values)

    def __len__(self) -> int:
        return len(self.values)


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, set):
        return frozenset(_freeze(item) for item in value)
    return value


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    if isinstance(value, frozenset):
        return {_thaw(item) for item in value}
    return copy.deepcopy(value)


_SNAPSHOT_LOCK = threading.Lock()
_PUBLISHED_SNAPSHOT: ConfigSnapshot | None = None


def build_non_sensitive_snapshot(
    env_values: Mapping[str, str] | None = None,
    *,
    strict: bool = True,
) -> ConfigSnapshot:
    """离线构建含历史策略的候选快照，不发布到全局引用。"""
    resolutions = resolve_config(env_values, strict=strict)
    values = {
        field.key: field.public_value(resolutions[field.key].value)
        for field in CONFIG_SCHEMA.fields
        if not field.secret
    }
    sources = {
        field.key: resolutions[field.key].source
        for field in CONFIG_SCHEMA.fields
    }
    return ConfigSnapshot(values, sources, revision=0)


def publish_config_snapshot(candidate: ConfigSnapshot, *, before_publish=None) -> ConfigSnapshot:
    """将已构建候选以一次 reference swap 发布，并绑定 revision。"""
    if not isinstance(candidate, ConfigSnapshot):
        raise TypeError("candidate 必须是 ConfigSnapshot")
    global _PUBLISHED_SNAPSHOT
    with _SNAPSHOT_LOCK:
        previous = _PUBLISHED_SNAPSHOT
        revision = previous.revision + 1 if previous is not None else 0
        # 构建完整不可变对象后只执行一次全局引用替换；读者拿到的对象中
        # values/sources/revision 永远属于同一版本。
        published = ConfigSnapshot(candidate.values, candidate.sources, revision)
        # Fencing after allocation and under the publication lock prevents a
        # late observer from briefly exposing a candidate it must roll back.
        if before_publish is not None:
            before_publish()
        _PUBLISHED_SNAPSHOT = published
        return published


def _published_snapshot() -> ConfigSnapshot:
    global _PUBLISHED_SNAPSHOT
    snapshot = _PUBLISHED_SNAPSHOT
    if snapshot is not None:
        return snapshot
    # 首次读取兼容坏环境变量的历史回退语义；严格校验留给 reload/save。
    candidate = build_non_sensitive_snapshot(strict=False)
    with _SNAPSHOT_LOCK:
        if _PUBLISHED_SNAPSHOT is None:
            _PUBLISHED_SNAPSHOT = ConfigSnapshot(candidate.values, candidate.sources, 0)
        return _PUBLISHED_SNAPSHOT


def config_revision() -> int:
    return _published_snapshot().revision


def mark_config_revision(candidate: ConfigSnapshot | None = None) -> int:
    """兼容旧调用方；新 reload 应显式传入已预构建候选。"""
    prepared = candidate if candidate is not None else build_non_sensitive_snapshot(strict=True)
    return publish_config_snapshot(prepared).revision


def non_sensitive_snapshot() -> ConfigSnapshot:
    """返回当前已发布的稳定快照；不重新读取环境或逐项拼装。"""
    return _published_snapshot()


get_non_sensitive_snapshot = non_sensitive_snapshot
snapshot_non_sensitive = non_sensitive_snapshot
get_config_snapshot = non_sensitive_snapshot


def render_env_example() -> str:
    """稳定的 `.env.example` 可编辑配置段生成入口。"""
    return render_env_example_section()


__all__ = [
    "CONFIG_SCHEMA", "SCHEMA", "CONFIG_FIELDS", "DEFAULTS", "ConfigField",
    "ConfigOption", "ConfigResolution", "ConfigSnapshot", "ConfigSchema",
    "ConfigValidationError", "LEGACY_ENV_OVERRIDE_TYPES", "schema_default",
    "validate_value", "validate_config_updates", "resolve_config", "resolve_field",
    "effective_config", "get_effective_config", "effective_config_metadata",
    "non_sensitive_snapshot", "get_non_sensitive_snapshot", "snapshot_non_sensitive",
    "get_config_snapshot", "config_revision", "mark_config_revision",
    "build_non_sensitive_snapshot", "publish_config_snapshot",
    "render_env_example_section", "render_env_example", "apply_env_namespace",
]
