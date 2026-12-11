"""配置 schema 的延迟注册和模块兼容字段。"""
from __future__ import annotations

import copy
import threading
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from config.schema_data.constraints import (
    LEGACY_ENV_OVERRIDE_TYPES, _ALIASES, _PROVIDER_PROXY_KEYS, _RESTART_KEYS, _SECRET_KEYS,
)
from config.schema_data.definitions import _DEFAULTS, _FIELD_DEFINITIONS, _OPTIONS, _RANGES
from config.schema_types import ConfigField


def _legacy_fields() -> list[dict[str, Any]]:
    """返回兼容旧字段表形状的 schema-owned 定义副本。

    函数名保留是为了减少内部/外部旧调用方的迁移成本；它不再导入
    ``webui.config_editor``。
    """
    return [copy.deepcopy(field) for field in _FIELD_DEFINITIONS]


def _build_fields(legacy_fields: Iterable[Mapping[str, Any]]) -> tuple[ConfigField, ...]:
    from config.runtime import is_bootstrap_key
    fields: list[ConfigField] = []
    seen: set[str] = set()
    for legacy in legacy_fields:
        key = str(legacy.get("key") or "").strip()
        if not key or key in seen:
            continue
        seen.add(key)
        if key not in _DEFAULTS:
            raise RuntimeError(f"schema 缺少默认值: {key}")
        min_value, max_value = _RANGES.get(key, (None, None))
        options = _OPTIONS.get(key, ())
        aliases = MappingProxyType(dict(_ALIASES.get(key, {})))
        hot_edit = "restart" if key in _RESTART_KEYS else "safe"
        fields.append(ConfigField(
            key=key,
            file=legacy.get("file"),
            type=str(legacy.get("type") or "str"),
            default=copy.deepcopy(_DEFAULTS[key]),
            group=str(legacy.get("group") or "其他"),
            label=str(legacy.get("label") or key),
            help=(str(legacy.get("help") or "") if is_bootstrap_key(key) else
                  str(legacy.get("help") or "").replace(".env", "数据库")),
            storage="env" if is_bootstrap_key(key) else "database",
            editable=bool(legacy.get("editable", True)),
            options=options,
            min_value=min_value,
            max_value=max_value,
            secret=key in _SECRET_KEYS or bool(legacy.get("secret")),
            aliases=aliases,
            restart=key in _RESTART_KEYS,
            hot_edit=hot_edit,
            allow_prefix="provider:" if key in _PROVIDER_PROXY_KEYS else None,
            csv_options=tuple(option.value for option in _OPTIONS.get(key, ()) if key in {"EMAIL_SOURCE", "EMAIL_DERIVATION_SOURCES", "ROXY_RANDOM_OS_CHOICES"}),
        ))
    return tuple(fields)


class ConfigSchema:
    """延迟构建、映射兼容的配置 schema registry。"""

    def __init__(self) -> None:
        self._fields: tuple[ConfigField, ...] | None = None
        self._by_key: dict[str, ConfigField] = {}
        self._lock = threading.RLock()

    def _ensure_loaded(self) -> None:
        if self._fields is not None:
            return
        with self._lock:
            if self._fields is None:
                fields = _build_fields(_legacy_fields())
                self._fields = fields
                self._by_key = {field.key: field for field in fields}

    @property
    def fields(self) -> tuple[ConfigField, ...]:
        self._ensure_loaded()
        assert self._fields is not None
        return self._fields

    @property
    def editable_fields(self) -> tuple[ConfigField, ...]:
        return tuple(field for field in self.fields if field.editable)

    def get(self, key: str, default: ConfigField | None = None) -> ConfigField | None:
        self._ensure_loaded()
        return self._by_key.get(key, default)

    def __getitem__(self, key: str) -> ConfigField:
        self._ensure_loaded()
        return self._by_key[key]

    def __contains__(self, key: object) -> bool:
        self._ensure_loaded()
        return key in self._by_key

    def __iter__(self):
        return iter(self.fields)

    def __len__(self) -> int:
        return len(self.fields)

    def keys(self):
        self._ensure_loaded()
        return self._by_key.keys()

    def values(self):
        self._ensure_loaded()
        return self._by_key.values()

    def items(self):
        self._ensure_loaded()
        return self._by_key.items()

    def metadata(self) -> list[dict[str, Any]]:
        return [field.metadata() for field in self.editable_fields]

    def restart_keys(self) -> frozenset[str]:
        return frozenset(field.key for field in self.editable_fields if field.restart)

    def fields_for_module(self, module: str | None, namespace: Mapping[str, Any]) -> list[ConfigField]:
        """返回当前模块应处理的 schema 字段和兼容 env 字段。"""
        fields = [
            field for field in self.fields
            if field.module == module and field.key in namespace
        ]
        known = {field.key for field in fields}
        for key in LEGACY_ENV_OVERRIDE_TYPES:
            if key in namespace and key not in known:
                fields.append(ConfigField(
                    key=key,
                    file=None,
                    type=LEGACY_ENV_OVERRIDE_TYPES[key],
                    default=copy.deepcopy(namespace[key]),
                    group="其他",
                    label=key,
                    help="兼容环境变量",
                    editable=False,
                ))
        return fields

    def editor_metadata(self, legacy_fields: Iterable[Mapping[str, Any]] | None = None) -> list[dict[str, Any]]:
        # 参数只为兼容旧调用方保留；展示、解析和快照都按 key 唯一，
        # 同一定时任务的全部参数只在“定时任务”中维护。
        if legacy_fields is None:
            return self.metadata()
        return [field.metadata() for field in _build_fields(legacy_fields) if field.editable]


CONFIG_SCHEMA = ConfigSchema()
SCHEMA = CONFIG_SCHEMA
CONFIG_FIELDS = CONFIG_SCHEMA
DEFAULTS = MappingProxyType(_DEFAULTS)


def schema_default(key: str) -> Any:
    """取得字段默认值的深拷贝，供 config 子模块声明兼容常量。"""
    try:
        return copy.deepcopy(_DEFAULTS[key])
    except KeyError as exc:
        raise KeyError(f"schema 未定义字段: {key}") from exc
