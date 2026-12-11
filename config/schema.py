# -*- coding: utf-8 -*-
"""统一配置 schema、环境解析、校验和非敏感快照。

这里是 WebUI 可编辑配置的运行时契约。完整字段定义（文件归属、类型、
分组、文案、默认值、范围、选项、别名、敏感性和生效策略）由这里的注册表与静态定义包管理。
WebUI 只消费已生成的元数据，CLI 和配置模块可直接使用此入口。

配置模块通过 :func:`schema_default` 取得默认值，环境覆盖通过
``config.env_loader.apply_env_overrides`` 走本 registry。请求处理不再读取
``config/*.py`` 源码；源码 AST 解析仅保留在旧兼容 helper 中。
"""
from __future__ import annotations

import copy
import math
import os
import re
import threading
from dataclasses import dataclass, field as dataclass_field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from config.operation_drivers import PROTOCOL_VERSION_OPTIONS, operation_driver_options
from config.schema_data.constraints import (
    LEGACY_ENV_OVERRIDE_TYPES,
    _ALIASES,
    _DYNAMIC_PATTERNS,
    _PLACEHOLDER_EMPTY,
    _PROVIDER_PROXY_KEYS,
    _RESTART_KEYS,
    _SECRET_KEYS,
    build_ranges,
)
from config.schema_data.defaults_registration import REGISTRATION_DEFAULTS
from config.schema_data.defaults_email import EMAIL_DEFAULTS
from config.schema_data.defaults_network import NETWORK_DEFAULTS
from config.schema_data.defaults_integrations import INTEGRATION_DEFAULTS
from config.schema_data.fields_runtime import RUNTIME_FIELDS
from config.schema_data.fields_registration import REGISTRATION_FIELDS
from config.schema_data.fields_browser import BROWSER_FIELDS
from config.schema_data.fields_email import EMAIL_FIELDS
from config.schema_data.fields_network import NETWORK_FIELDS
from config.schema_data.fields_integrations import INTEGRATION_FIELDS
from config.schema_data.options import build_options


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


@dataclass(frozen=True)
class ConfigOption:
    value: str
    label: str


@dataclass(frozen=True)
class ConfigField:
    """一个可配置字段的完整 schema。"""

    key: str
    file: str | None
    type: str
    default: Any
    group: str
    label: str
    help: str
    storage: str = "database"
    options: tuple[ConfigOption, ...] = ()
    min_value: int | float | None = None
    max_value: int | float | None = None
    secret: bool = False
    aliases: Mapping[str, str] = dataclass_field(default_factory=lambda: MappingProxyType({}))
    restart: bool = False
    hot_edit: str = "safe"
    allow_prefix: str | None = None
    csv_options: tuple[str, ...] = ()
    editable: bool = True

    @property
    def module(self) -> str | None:
        if not self.file:
            return None
        return f"config.{Path(self.file).stem}"

    @property
    def range(self) -> dict[str, int | float]:
        out: dict[str, int | float] = {}
        if self.min_value is not None:
            out["min"] = self.min_value
        if self.max_value is not None:
            out["max"] = self.max_value
        return out

    def clone_default(self) -> Any:
        return copy.deepcopy(self.default)

    def public_value(self, value: Any) -> Any:
        """规范化只用于展示/API 的值，不改变兼容模块中的旧别名。"""
        if self.type != "str" or not isinstance(value, str):
            return copy.deepcopy(value)
        return self.aliases.get(value.strip(), value.strip())

    def metadata(self) -> dict[str, Any]:
        """转换为前端可直接消费的字段元数据。"""
        out: dict[str, Any] = {
            "key": self.key,
            "file": self.file,
            "module": self.module,
            "type": self.type,
            "default": self.clone_default(),
            "group": self.group,
            "label": self.label,
            "help": self.help,
            "storage": self.storage,
            "secret": self.secret,
            "aliases": dict(self.aliases),
            "restart": self.restart,
            "requires_restart": self.restart,
            "hot_edit": self.hot_edit,
            "editable": self.editable,
        }
        if self.options:
            out["options"] = [
                {"value": option.value, "label": option.label}
                for option in self.options
                if self.key != "EMAIL_SOURCE" or option.value in _LOCAL_EMAIL_SOURCE_VALUES
            ]
        if self.range:
            out["range"] = self.range
            if "min" in self.range:
                out["min"] = self.range["min"]
            if "max" in self.range:
                out["max"] = self.range["max"]
        if self.allow_prefix:
            out["allow_prefix"] = self.allow_prefix
        if self.csv_options:
            out["csv_options"] = [value for value in self.csv_options
                                  if self.key != "EMAIL_SOURCE" or value in _LOCAL_EMAIL_SOURCE_VALUES]
        if self.key in {"PROXY_POOL_COUNTRIES", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_DEFAULT_COUNTRY", "REGISTRATION_COUNTRY", "ACCOUNT_AT_REFRESH_COUNTRY"}:
            from config.countries import ISO_3166_ALPHA2

            out["country_codes"] = sorted(ISO_3166_ALPHA2)
        return out


@dataclass(frozen=True)
class ConfigResolution:
    value: Any
    source: str
    source_key: str | None = None
    configured: bool = False
    invalid: bool = False


def _option(value: str, label: str | None = None) -> ConfigOption:
    return ConfigOption(value, label or value)


def _options(*items: tuple[str, str] | str) -> tuple[ConfigOption, ...]:
    return tuple(
        _option(item[0], item[1]) if isinstance(item, tuple) else _option(item)
        for item in items
    )


# 默认值集中在这里。配置模块只保留兼容常量名，并通过 schema_default() 取值。
CONCURRENCY_WORKER_DEFAULTS = {
    "GLOBAL_TASK_WORKERS": 3,
    "REGISTRATION_ROXY_WORKERS": 3,
    "REGISTRATION_PROTO2_WORKERS": 3,
    "REGISTRATION_RUST_WORKERS": 3,
    "ACCOUNT_LIVE_CHECK_WORKERS": 3,
    "ACCOUNT_TOKEN_REFRESH_WORKERS": 3,
    "ACCOUNT_PLAN_CHECK_WORKERS": 3,
    "ACCOUNT_DEACTIVATION_MAIL_WORKERS": 3,
    "ACCOUNT_PASSWORD_SETUP_WORKERS": 3,
    "ACCOUNT_PASSWORD_CHANGE_WORKERS": 3,
    "ACCOUNT_TWOFA_SETUP_WORKERS": 3,
    "ACCOUNT_TWOFA_CHANGE_WORKERS": 3,
    "ACCOUNT_SETUP_WORKERS": 3,
    "ACCOUNT_EMAIL_CHANGE_WORKERS": 3,
    "CODEX_OAUTH_WORKERS": 3,
    "CODEX_TOKEN_REFRESH_WORKERS": 3,
    "SUB2API_SYNC_WORKERS": 3,
    "C2A_SYNC_WORKERS": 3,
    "EMAIL_IMPORT_WORKERS": 1,
    "SUB2API_SCAN_WORKERS": 1,
    "MAINTENANCE_CHECK_WORKERS": 1,
    "SALES_SYNC_WORKERS": 1,
}
_DEFAULTS: dict[str, Any] = {
    **CONCURRENCY_WORKER_DEFAULTS,
    **REGISTRATION_DEFAULTS,
    **EMAIL_DEFAULTS,
    **NETWORK_DEFAULTS,
    **INTEGRATION_DEFAULTS,
}


_FIELD_DEFINITIONS = [
    *RUNTIME_FIELDS,
    *REGISTRATION_FIELDS,
    *BROWSER_FIELDS,
    *EMAIL_FIELDS,
    *NETWORK_FIELDS,
    *INTEGRATION_FIELDS,
]


_OPTIONS: dict[str, tuple[ConfigOption, ...]] = build_options(_options, PROTOCOL_VERSION_OPTIONS, operation_driver_options)
_RANGES: dict[str, tuple[int | float | None, int | float | None]] = build_ranges(CONCURRENCY_WORKER_DEFAULTS)


def _legacy_fields() -> list[dict[str, Any]]:
    """返回兼容旧字段表形状的 schema-owned 定义副本。

    函数名保留是为了减少内部/外部旧调用方的迁移成本；它不再导入
    ``webui.config_editor``。
    """
    return [copy.deepcopy(field) for field in _FIELD_DEFINITIONS]


_LOCAL_EMAIL_SOURCE_VALUES = frozenset({"outlook", "generic_api", "cloudflare_domain", "icloud_hide", "email_butler"})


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


def _normalize_string(value: Any) -> str:
    text = "" if value is None else str(value).strip()
    if text.lower() in {item.lower() for item in _PLACEHOLDER_EMPTY}:
        return ""
    return text


def _coerce(value: Any, field: ConfigField, *, strict: bool) -> Any:
    if field.type == "bool":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"true", "1", "yes", "on", "y"}:
                return True
            if normalized in {"false", "0", "no", "off", "n"}:
                return False
        if strict:
            raise ValueError("必须是布尔值")
        raise ValueError("布尔值无法解析")

    if field.type == "int":
        if isinstance(value, bool):
            raise ValueError("必须是整数")
        if isinstance(value, int):
            return value
        text = str(value).strip()
        if not re.fullmatch(r"[+-]?\d+", text):
            raise ValueError("必须是整数")
        return int(text)

    if field.type == "float":
        if isinstance(value, bool):
            raise ValueError("必须是数字")
        try:
            result = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("必须是数字") from exc
        if not math.isfinite(result):
            raise ValueError("必须是有限数字")
        return result

    if field.type == "list_str_multiline":
        if isinstance(value, str):
            try:
                import ast
                parsed = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                parsed = None
            if isinstance(parsed, (list, tuple)):
                values = parsed
            else:
                values = value.splitlines()
        elif isinstance(value, (list, tuple)):
            values = value
        else:
            raise ValueError("必须是字符串列表")
        if field.key in {"PROXY_POOL_COUNTRIES", "PLAN_CHECK_COUNTRIES"}:
            # NA 是纳米比亚的合法代码，不能按通用空占位过滤。
            return [str(item).strip() for item in values if item is not None and str(item).strip()]
        return [item for item in (_normalize_string(item) for item in values) if item]

    if field.type != "str":
        raise ValueError(f"不支持的类型: {field.type}")
    if isinstance(value, (dict, list, tuple, set)):
        raise ValueError("必须是字符串")
    text = "" if value is None else str(value).strip()
    if field.key in {"PROXY_POOL_DEFAULT_COUNTRY", "REGISTRATION_COUNTRY", "ACCOUNT_AT_REFRESH_COUNTRY"}:
        # NA 是纳米比亚，不是通用空占位。
        return text
    # ``none`` 是通用空占位，但也是 CLOUDFLARE_AUTH_MODE 的合法
    # canonical option；选项值必须先于通用空值语义保留。
    option_values = {option.value.casefold() for option in field.options}
    if text.casefold() in {item.casefold() for item in _PLACEHOLDER_EMPTY}:
        if text.casefold() not in option_values:
            return ""
    return text


def _validate_value(field: ConfigField, value: Any, *, strict: bool) -> Any:
    result = _coerce(value, field, strict=strict)
    if (field.key.startswith("SUB2API_UPLOAD_") or field.key == "SUB2API_MONITOR_GROUP_IDS") and result:
        if field.key in {"SUB2API_UPLOAD_GROUP_IDS", "SUB2API_MONITOR_GROUP_IDS"}:
            parts = re.split(r"[,，\s]+", result)
            if any(not re.fullmatch(r"[1-9]\d*", item) for item in parts if item):
                raise ValueError("分组 ID 必须是逗号分隔的正整数")
            result = ",".join(dict.fromkeys(str(int(item)) for item in parts if item))
        elif field.key in {"SUB2API_UPLOAD_PROXY_ID", "SUB2API_UPLOAD_CONCURRENCY", "SUB2API_UPLOAD_PRIORITY"}:
            if not re.fullmatch(r"\d+", result):
                raise ValueError("必须填写非负整数或留空")
            if int(result) < (0 if field.key == "SUB2API_UPLOAD_PRIORITY" else 1):
                raise ValueError("代理 ID 与并发数必须大于 0，优先级不能小于 0")
            if int(result) > 10000:
                raise ValueError("不能大于 10000")
            result = str(int(result))
        elif field.key == "SUB2API_UPLOAD_LOAD_FACTOR":
            if not re.fullmatch(r"[1-9]\d*", result) or int(result) > 10000:
                raise ValueError("负载因子必须是 1-10000 的整数")
    if field.key == "BROWSER_DATA_SAVER_BLOCKED_PROXY_HOSTS":
        normalized = []
        for host in result:
            host = str(host).lower().rstrip(".").removeprefix("*.")
            if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,62}\.)+[a-z0-9-]{2,63}", host):
                raise ValueError("仅填写域名，每行一个；不要包含 URL、端口或路径")
            if host not in normalized:
                normalized.append(host)
        result = normalized
    if field.key == "PROXY_POOL" and strict:
        from urllib.parse import urlsplit

        for index, address in enumerate(result, 1):
            try:
                parsed = urlsplit(address)
                valid = parsed.scheme in {"http", "https", "socks5", "socks5h"} and bool(parsed.hostname) and bool(parsed.port)
            except ValueError:
                valid = False
            if not valid:
                raise ValueError(f"第 {index} 条代理地址需要完整的协议、主机和有效端口")
        result = list(dict.fromkeys(result))
        return result
    if field.key == "REGISTRATION_COUNTRY":
        from config.countries import ISO_3166_ALPHA2

        parts = [part.strip().upper() for part in re.split(r"[,，\s]+", result) if part.strip()]
        countries = list(dict.fromkeys(parts))
        if not countries or any(country not in ISO_3166_ALPHA2 for country in countries):
            raise ValueError("请选择有效的 ISO 两位国家代码")
        return ",".join(countries)
    if field.key in {"PROXY_POOL_DEFAULT_COUNTRY", "ACCOUNT_AT_REFRESH_COUNTRY"}:
        from config.countries import ISO_3166_ALPHA2

        result = result.upper()
        if field.key == "ACCOUNT_AT_REFRESH_COUNTRY" and not result:
            return ""
        if result not in ISO_3166_ALPHA2:
            raise ValueError("请选择有效的 ISO 两位国家代码")
        return result
    if field.key == "PLAN_CHECK_COUNTRIES":
        from config.countries import normalize_plan_check_countries

        return normalize_plan_check_countries(result)
    if field.key in {"PROXY_POOL_COUNTRIES"}:
        from config.countries import normalize_proxy_pool_countries

        return normalize_proxy_pool_countries(result)
    if field.type == "list_str_multiline" and field.options:
        allowed = {option.value.casefold(): option.value for option in field.options}
        normalized = []
        for item in result:
            canonical = allowed.get(item.casefold())
            if canonical is None:
                if strict:
                    raise ValueError("包含未支持的选项")
                canonical = item
            if canonical not in normalized:
                normalized.append(canonical)
        return normalized
    if field.type in {"int", "float"}:
        if field.min_value is not None and result < field.min_value:
            raise ValueError(f"不得小于 {field.min_value}")
        if field.max_value is not None and result > field.max_value:
            raise ValueError(f"不得大于 {field.max_value}")

    if field.type == "str":
        if field.csv_options:
            allowed = {option.value.casefold(): option.value for option in field.options}
            values = list(dict.fromkeys(allowed.get(part.strip().casefold(), part.strip()) for part in result.split(",") if part.strip()))
            invalid = [part for part in values if part not in allowed.values()]
            if invalid and strict:
                raise ValueError("包含未支持的选项")
            result = ",".join(values)
        elif field.options:
            option_values = {option.value.casefold(): option.value for option in field.options}
            lowered = result.casefold()
            if lowered in option_values:
                result = option_values[lowered]
            elif result in field.aliases:
                # 保存 API 采用 canonical 值；运行时覆盖会保留旧 alias。
                result = result
            elif field.allow_prefix and result.startswith(field.allow_prefix) and result[len(field.allow_prefix):].strip():
                result = result
            elif field.key == "PROXY_1024_REGION" and _DYNAMIC_PATTERNS[field.key].fullmatch(result):
                result = result.upper() if result not in {"", "Rand"} else result
            elif strict:
                raise ValueError("不在允许选项中")
        elif field.key in _DYNAMIC_PATTERNS and result and not _DYNAMIC_PATTERNS[field.key].fullmatch(result):
            if strict:
                raise ValueError("格式不合法")

    if field.key == "PROXY_1024_REGION" and result and not _DYNAMIC_PATTERNS[field.key].fullmatch(result):
        if strict:
            raise ValueError("必须是两位地区代码或 Rand")
    return result


def validate_value(key: str, value: Any) -> Any:
    """按 schema 校验并返回用于保存的规范化值。"""
    field = CONFIG_SCHEMA.get(key)
    if field is None:
        raise ConfigValidationError({key: "未定义配置字段"})
    try:
        return _validate_value(field, value, strict=True)
    except ValueError as exc:
        raise ConfigValidationError({key: str(exc)}) from exc


def _cross_field_errors(
    values: Mapping[str, Any],
    *,
    updated_keys: Iterable[str] | None = None,
) -> dict[str, str]:
    """返回依赖多个字段的候选配置错误。"""
    errors: dict[str, str] = {}
    if values.get("USE_EMAIL_SERVICE") and not str(values.get("EMAIL_SOURCE", "")).strip():
        errors["EMAIL_SOURCE"] = "自动取邮箱模式至少启用一个邮箱来源"
    if (
        values.get("ACCOUNT_LIVE_CHECK_DRIVER") == "browser_roxy"
        and not values.get("ACCOUNT_LIVE_CHECK_BROWSER_ENABLED")
    ):
        errors["ACCOUNT_LIVE_CHECK_DRIVER"] = (
            "选择 browser_roxy 前必须开启 ACCOUNT_LIVE_CHECK_BROWSER_ENABLED"
        )
    try:
        pool_min = int(values.get("PROXY_POOL_MIN_READY"))
        pool_max = int(values.get("PROXY_POOL_MAX_SIZE"))
        if pool_min > pool_max:
            errors["PROXY_POOL_MIN_READY"] = "代理池最小可用库存不能超过最大容量"
            errors["PROXY_POOL_MAX_SIZE"] = "代理池最大容量不能小于最小可用库存"
    except (TypeError, ValueError):
        # 各字段自身的类型/范围错误已由 _validate_value 报告。
        pass
    proxy_api_sources = {
        "1024proxy": ("PROXY_1024", "1024Proxy"),
        "711proxy": ("PROXY_711", "711Proxy"),
    }
    source = values.get("PROXY_POOL_SOURCE")
    source_config = proxy_api_sources.get(source)
    try:
        if source_config:
            prefix, label = source_config
            if int(values.get(f"{prefix}_SESSION_MINUTES")) * 60 <= int(values.get("PROXY_POOL_MIN_TTL")):
                errors["PROXY_POOL_MIN_TTL"] = f"最短剩余寿命必须小于 {label} 会话时长，并为出口检测预留时间"
    except (TypeError, ValueError):
        pass
    proxy_supply_keys = {"PROXY_POOL_SOURCE", "PROXY_POOL", *(f"{prefix}_API_URL" for prefix, _ in proxy_api_sources.values())}
    if updated_keys is not None and proxy_supply_keys.intersection(updated_keys):
        if source == "manual" and not values.get("PROXY_POOL"):
            errors["PROXY_POOL"] = "手动来源至少需要一条完整代理地址"
        elif source_config:
            prefix, label = source_config
            api_key = f"{prefix}_API_URL"
            if not str(values.get(api_key) or "").strip():
                errors[api_key] = f"{label} 来源需要配置提取 API"
    return errors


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


def _environment_values() -> dict[str, str]:
    from config.env_loader import dotenv_loading_disabled, read_env_file
    from config import runtime

    values = {str(key): str(value) for key, value in os.environ.items()}
    database = runtime.load_values()
    if database is not None:
        # load_values 已清理旧运行环境，重新取值，不能把清理前的副本合回去。
        return {str(key): str(value) for key, value in os.environ.items()}
    # 尚未迁移的只读兼容；正式写入必须先显式迁移。
    if not dotenv_loading_disabled():
        values.update({str(key): str(value) for key, value in read_env_file().items()})
    return values


def _raw_for_field(field: ConfigField, values: Mapping[str, str]) -> tuple[str | None, str | None]:
    if field.key in values:
        return values[field.key], field.key
    # 只在新字段缺席时读取旧配置；显式保存新字段后不再受旧来源影响。
    legacy_source = str(values.get("REGISTRATION_PROXY_MODE", "")).strip().casefold()
    if field.key == "PROXY_POOL_SOURCE" and legacy_source in {"pool", "1024"}:
        return ("manual" if legacy_source == "pool" else "1024proxy"), "REGISTRATION_PROXY_MODE"
    if field.key == "REGISTRATION_COUNTRY":
        # 复用旧池默认国家的完整解析语义，坏旧配置仍沿用当时实际生效的 JP。
        # 显式设置新字段后已由上方直接返回，不再受旧字段影响。
        legacy_country = resolve_field(CONFIG_SCHEMA["PROXY_POOL_DEFAULT_COUNTRY"], values)
        if legacy_country.source == "env":
            return legacy_country.value, legacy_country.source_key
    if field.key == "PROXY_POOL_DEFAULT_COUNTRY":
        from config.countries import ISO_3166_ALPHA2
        from urllib.parse import parse_qs, urlsplit

        country = str(values.get("PROXY_1024_REGION", "")).strip().upper()
        source = "PROXY_1024_REGION"
        if not country:
            try:
                country = parse_qs(urlsplit(values.get("PROXY_1024_API_URL", "")).query).get("region", [""])[0].upper()
                source = "PROXY_1024_API_URL"
            except ValueError:
                country = ""
        if country in ISO_3166_ALPHA2:
            return country, source
    for alias in field.aliases:
        if alias in values:
            return values[alias], alias
    return None, None


def resolve_field(field: ConfigField, values: Mapping[str, str], *, strict: bool = False) -> ConfigResolution:
    raw, source_key = _raw_for_field(field, values)
    if field.key == "REGISTRATION_DRIVER" and raw is not None:
        from config.registration_drivers import normalize_registration_driver

        raw = normalize_registration_driver(raw)
    if field.key == "REGISTRATION_AUTH_MODE" and str(raw or "").strip().lower() == "otp":
        raw = "password"
    if raw is None:
        return ConfigResolution(field.clone_default(), "default", configured=False)
    text = str(raw).strip()
    explicit_empty_list = text == "" and field.key in {"PROXY_POOL", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_COUNTRIES", "EMAIL_SOURCE", "EMAIL_DERIVATION_SOURCES"}
    if not text and not explicit_empty_list:
        return ConfigResolution(field.clone_default(), "default", source_key=source_key, configured=False)
    try:
        value = _validate_value(field, raw, strict=True)
    except (TypeError, ValueError):
        if strict:
            raise
        return ConfigResolution(
            field.clone_default(), "default", source_key=source_key, configured=False, invalid=True
        )
    configured = bool(value) if field.secret and field.type == "list_str_multiline" else bool(text)
    return ConfigResolution(value, "env", source_key=source_key, configured=configured)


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
    # ``value/source/config_revision`` 是已发布快照；当前环境只放到
    # ``configured_*``。这样外部环境在未 reload 时会显式显示 pending，不能把
    # 尚未生效的值伪装成当前 effective value。
    revision = published.revision
    out: list[dict[str, Any]] = []
    # 每个配置只生成一个展示项，分组与 canonical 定义保持一致。
    for item in CONFIG_SCHEMA.editor_metadata():
        field = CONFIG_SCHEMA.get(item["key"])
        if field is None:
            continue
        resolution = resolutions[field.key]
        configured_value = "" if field.secret else field.public_value(resolution.value)
        published_value = "" if field.secret else published.get(
            field.key,
            field.public_value(field.clone_default()),
        )
        published_source = published.sources.get(field.key, "default")
        published_source_key = field.key if published_source in {"env", "database"} else None
        pending_reload = (
            resolution.invalid
            or resolution.source != published_source
            or (not field.secret and configured_value != published_value)
        )
        item.update({
            # Backward-compatible names now have an explicit published meaning.
            "value": published_value,
            "source": published_source,
            "published_effective_value": published_value,
            "published_effective_source": published_source,
            "published_source_key": published_source_key,
            "published_revision": revision,
            "configured_value": configured_value,
            "configured_source": resolution.source,
            "configured_source_key": resolution.source_key,
            "pending_reload": pending_reload,
            "pending": pending_reload,
            "source_key": published_source_key,
            "configured": bool(resolution.configured),
            "invalid_env": bool(resolution.invalid),
            "config_revision": revision,
        })
        # 不让 secret 的默认/别名/错误信息意外进入响应。
        if field.secret:
            item.pop("default", None)
        out.append(item)
    return out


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


def render_env_example_section() -> str:
    """仅生成可编辑启动配置，运行配置由数据库拥有。"""
    lines = [
        "# ---- WebUI editable config (generated from config.schema) ----",
        "# 仅保留启动配置；运行配置请在 WebUI 中保存到 PostgreSQL。",
    ]
    current_group = None
    for field in CONFIG_SCHEMA.editable_fields:
        if field.storage != "env":
            continue
        if field.group != current_group:
            current_group = field.group
            lines.extend(["", f"# [{current_group}]"])
        if field.help:
            lines.append(f"# {field.help}")
        if field.options:
            labels = ", ".join(option.value for option in field.options if option.value)
            if labels:
                lines.append(f"# options: {labels}")
        if field.secret or field.default in (None, ""):
            rendered = ""
        elif field.type == "bool":
            rendered = "True" if field.default else "False"
        elif field.type == "list_str_multiline":
            rendered = "\n".join(str(item) for item in field.default)
        else:
            rendered = str(field.default)
        lines.append(f"{field.key}={rendered}")
    lines.extend(["", "# ---- end generated config ----"])
    return "\n".join(lines) + "\n"


def render_env_example() -> str:
    """稳定的 `.env.example` 可编辑配置段生成入口。"""
    return render_env_example_section()


def apply_env_namespace(namespace: dict[str, Any], explicit_schema: Mapping[str, str] | None = None) -> None:
    """供 env_loader 调用的中央环境覆盖实现。"""
    from config.env_loader import ensure_loaded

    ensure_loaded()
    module = namespace.get("__name__")
    if explicit_schema is not None:
        fields = [
            ConfigField(
                key=key,
                file=None,
                type=value_type,
                default=copy.deepcopy(namespace.get(key)),
                group="其他",
                label=key,
                help="兼容环境变量",
                editable=False,
            )
            for key, value_type in explicit_schema.items()
            if key in namespace
        ]
    else:
        fields = CONFIG_SCHEMA.fields_for_module(module, namespace)

    for field in fields:
        raw, _ = _raw_for_field(field, os.environ)
        if raw is None:
            continue
        if not str(raw).strip() and field.key not in {"PROXY_POOL", "PLAN_CHECK_COUNTRIES", "PROXY_POOL_COUNTRIES", "ACCOUNT_AT_REFRESH_COUNTRY", "EMAIL_SOURCE"}:
            continue
        try:
            # 兼容旧模块的 protocol_direct 等别名：模块常量保留旧值，API 再公共化。
            namespace[field.key] = _validate_value(field, raw, strict=True)
            if field.type == "str" and raw.strip() in field.aliases:
                namespace[field.key] = raw.strip()
        except (TypeError, ValueError):
            # 与历史 env_value 行为一致：坏环境变量不让进程启动时被单字段击穿，
            # 但 WebUI 保存路径会严格拒绝同样的候选值。
            namespace[field.key] = copy.deepcopy(field.default)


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
